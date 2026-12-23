"""Lectura normalizada y retrieval gobernado de RuscaDBStore (mixin SP-18)."""

from __future__ import annotations

import datetime as _dt
import json
import math
import time
from typing import Any

from .ruscadb import RuscadbError, execute
from .ruscadb_store_shared import (
    _RRF_K,
    TRUST_TIER_WEIGHTS,
    _escape_literal,
    _safe_ident,
    logger,
)


class _RetrievalMixin:
    """Lectura normalizada y retrieval gobernado de RuscaDBStore (mixin SP-18)."""

    _handle: Any
    _heat_policy: Any
    _text_column: Any
    _cached_rows: Any
    _record_latency: Any
    _record_metadata: Any
    search: Any
    get_record: Any

    @staticmethod
    def _unwrap_scalar(value: Any) -> Any:
        """Desenvuelve un ``ScalarValue`` serializado (``{"Text": ...}``).

        Args:
            value: Valor crudo de una fila RQL.

        Returns:
            El valor escalar nativo.
        """
        if isinstance(value, dict) and len(value) == 1:
            key = next(iter(value))
            if key in ("Text", "Int", "UInt", "Float", "Bool", "Null", "TimestampMillis"):
                return value[key]
        return value

    def _parse_rows(self, rows: Any) -> list[dict[str, Any]]:
        """Normaliza filas RQL a ``{id, text, metadata}``.

        Args:
            rows: JSON serializado o lista de filas del motor.

        Returns:
            Lista de registros normalizados.
        """
        parsed = json.loads(rows) if isinstance(rows, str) else rows
        out: list[dict[str, Any]] = []
        for row in parsed or []:
            if not isinstance(row, dict):
                continue
            meta = self._unwrap_scalar(row.get("metadata"))
            if isinstance(meta, str):
                try:
                    meta = json.loads(meta)
                except json.JSONDecodeError:
                    meta = {"raw": meta}
            elif not isinstance(meta, dict):
                meta = {"value": meta}
            # Columnas de gobernanza indexables: si la metadata no las trae,
            # se exponen desde la fila (tablas nuevas).
            for column in ("source", "trust_tier", "session_id", "derived_from", "write_gate_verdict"):
                value = self._unwrap_scalar(row.get(column))
                if isinstance(value, str) and value and column not in meta:
                    meta[column] = value
            out.append(
                {
                    "id": self._unwrap_scalar(row.get("id")),
                    "text": self._unwrap_scalar(row.get("text")) or "",
                    "metadata": meta,
                    "created_at": self._unwrap_scalar(row.get("created_at")),
                    "raw": row,
                }
            )
        return out

    # ------------------------------------------------------------------
    # Gobernanza de retrieval: confianza + recencia
    # ------------------------------------------------------------------

    @staticmethod
    def _matches_filters(item: dict[str, Any], filters: dict[str, Any] | None) -> bool:
        """Comprueba igualdad campo->valor sobre el item o su metadata.

        Args:
            item: Resultado normalizado (``id``/``text``/``metadata``/...).
            filters: Filtros pedidos por el llamador (None = sin filtro).

        Returns:
            True si el item satisface todos los filtros.
        """
        if not filters:
            return True
        raw_meta = item.get("metadata")
        meta: dict[str, Any] = raw_meta if isinstance(raw_meta, dict) else {}
        for key, value in filters.items():
            if item.get(key) == value or meta.get(key) == value:
                continue
            return False
        return True

    @staticmethod
    def _trust_options(kwargs: dict[str, Any]) -> dict[str, Any]:
        """Extrae las opciones de gobernanza de retrieval de los kwargs.

        Args:
            kwargs: kwargs recibidos por ``search``/``full_text_search``/``hybrid_search``.

        Returns:
            dict con ``allow_quarantined``, ``min_trust``, ``half_life_days``
            e ``include_evicted``.
        """
        return {
            "allow_quarantined": bool(kwargs.get("allow_quarantined")),
            "min_trust": float(kwargs.get("min_trust", 0.0)),
            "half_life_days": kwargs.get("half_life_days"),
            "include_evicted": bool(kwargs.get("include_evicted")),
        }

    def _retrieval_options(self, kwargs: dict[str, Any], collection: str) -> dict[str, Any]:
        """Opciones de retrieval con la vida media de la politica de calor.

        Args:
            kwargs: Opciones explicitas del llamador.
            collection: Coleccion consultada.

        Returns:
            Opciones efectivas (``half_life_days`` de la politica si aplica).
        """
        options = self._trust_options(kwargs)
        if options["half_life_days"] is None and self._heat_policy is not None:
            options["half_life_days"] = self._heat_policy.half_life_for(collection)
        return options

    @staticmethod
    def _age_days(created_at: Any, reference: _dt.datetime) -> float | None:
        """Antiguedad en dias de un timestamp ISO-8601.

        Args:
            created_at: Timestamp (str ISO o datetime).
            reference: Instante de referencia (UTC aware).

        Returns:
            Dias transcurridos, o ``None`` si no se puede interpretar.
        """
        if isinstance(created_at, _dt.datetime):
            moment = created_at
        elif isinstance(created_at, str) and created_at:
            try:
                moment = _dt.datetime.fromisoformat(created_at)
            except ValueError as exc:
                logger.debug(
                    "WHAT: timestamp ISO invalido; WHY: %s; WHERE: RuscaDBStore._age_days(created_at=%r)",
                    exc,
                    created_at,
                )
                return None
        else:
            return None
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=_dt.UTC)
        delta = reference - moment.astimezone(_dt.UTC)
        return max(delta.total_seconds() / 86400.0, 0.0)

    def _apply_trust_and_recency(
        self,
        items: list[dict[str, Any]],
        top_k: int,
        *,
        allow_quarantined: bool = False,
        min_trust: float = 0.0,
        half_life_days: float | None = None,
        include_evicted: bool = False,
        now: _dt.datetime | None = None,
    ) -> list[dict[str, Any]]:
        """Filtra por confianza y pondera por recencia (retrieval gobernado).

        Modelo (frontier 2026): el score final es
        ``score * trust_weight * 0.5 ** (edad_dias / half_life)``. Las entradas
        en cuarentena se excluyen salvo ``allow_quarantined=True``
        (deny-by-default, MAPLE-Guard). Sin ``half_life_days`` no hay
        decaimiento (ranking identico al del motor).

        Args:
            items: Resultados ya puntuados por el motor.
            top_k: Numero maximo de resultados devueltos.
            allow_quarantined: Servir tambien entradas en cuarentena.
            min_trust: Peso minimo de confianza aceptado.
            half_life_days: Vida media del decaimiento en dias (None = off).
            include_evicted: Incluir entradas evacuadas por la politica de calor.
            now: Instante de referencia para la edad (default UTC actual).

        Returns:
            Lista filtrada, re-puntuada y ordenada por score descendente.
        """
        reference = now or _dt.datetime.now(_dt.UTC)
        decay_rate = 0.0
        if half_life_days and float(half_life_days) > 0:
            # ln(2)/vida_media: un solo logaritmo por consulta en vez de una
            # division + pow por cada resultado.
            decay_rate = math.log(2.0) / float(half_life_days)
        kept: list[dict[str, Any]] = []
        for item in items:
            raw_meta = item.get("metadata")
            meta: dict[str, Any] = raw_meta if isinstance(raw_meta, dict) else {}
            if meta.get("evicted") and not include_evicted:
                logger.debug("retrieval: entrada evacuada excluida id=%s", item.get("id"))
                continue
            tier = str(meta.get("trust_tier") or "user_stated")
            weight = TRUST_TIER_WEIGHTS.get(tier)
            if weight is None:
                weight = TRUST_TIER_WEIGHTS["external"]
            if tier == "quarantined" and not allow_quarantined:
                logger.debug("retrieval: entrada en cuarentena excluida id=%s", item.get("id"))
                continue
            if weight < min_trust:
                continue
            recency = 1.0
            if decay_rate > 0.0:
                # Refuerzo por uso: last_accessed (si existe) manda sobre
                # created_at; recordar una memoria la rejuvenece (MemoryBank).
                stamp = (
                    meta.get("last_accessed")
                    or item.get("last_accessed")
                    or item.get("created_at")
                    or meta.get("created_at")
                )
                age = self._age_days(stamp, reference)
                if age is not None:
                    recency = math.exp(-decay_rate * age)
            base = float(item.get("score", 0.0))
            item["trust_tier"] = tier
            item["trust_weight"] = weight
            item["recency_weight"] = recency
            item["score"] = base * weight * recency
            kept.append(item)
        kept.sort(key=lambda entry: entry.get("score", 0.0), reverse=True)
        return kept[:top_k]

    def full_text_search(self, collection: str, query: str, top_k: int = 10, **kwargs: Any) -> list[dict[str, Any]]:
        """Busqueda FTS BM25 (``MATCH``) con gobernanza de confianza.

        Args:
            collection: Coleccion destino.
            query: Texto de consulta.
            top_k: Numero maximo de resultados.
            **kwargs: ``filters``, ``allow_quarantined``, ``min_trust``,
                ``half_life_days``.

        Returns:
            Lista de ``{id, metadata, score, trust_tier}`` ordenada por BM25.
        """
        if not query.strip():
            return []
        column = self._text_column(collection)
        sql = (
            f"SELECT * FROM {_safe_ident(collection)} "  # nosec B608
            f"WHERE MATCH({column}, '{_escape_literal(query)}')"
        )
        started = time.perf_counter()
        try:
            rows = self._cached_rows(sql, collection)
        except RuscadbError as exc:
            self._record_latency("full_text_search", started)
            logger.warning("full_text_search en '%s' fallo: %s", collection, exc)
            return []
        out = self._parse_rows(rows)
        out = [item for item in out if self._matches_filters(item, kwargs.get("filters"))]
        for rank, item in enumerate(out):
            item["score"] = 1.0 / (rank + 1)
        result = self._apply_trust_and_recency(out, top_k, **self._retrieval_options(kwargs, collection))
        self._record_latency("full_text_search", started)
        return result

    def hybrid_search(
        self,
        collection: str,
        query_vector: Any,
        query_text: str = "",
        top_k: int = 5,
        **kwargs: Any,
    ) -> list[dict[str, Any]]:
        """Fusiona KNN + BM25 con Reciprocal Rank Fusion (RRF) gobernado.

        Implementa RRF (Cormack et al., 2009) con ``k=60``: robusta a escalas
        distintas de score y estandar en retrieval hibrido (RAG-Fusion). El
        resultado se pondera por confianza de procedencia y, opcionalmente,
        por recencia.

        Args:
            collection: Coleccion destino.
            query_vector: Vector de consulta.
            query_text: Texto de consulta (opcional).
            top_k: Numero de resultados fusionados.
            **kwargs: ``filters``, ``allow_quarantined``, ``min_trust``,
                ``half_life_days``.

        Returns:
            Lista fusionada, deduplicada y gobernada por id.
        """
        options = self._retrieval_options(kwargs, collection)
        filters = kwargs.get("filters")
        dense = self.search(collection, query_vector, top_k=top_k * 2, **options, filters=filters)
        sparse = (
            self.full_text_search(collection, query_text, top_k=top_k * 2, **options, filters=filters)
            if query_text
            else []
        )
        fused: dict[str, dict[str, Any]] = {}
        for source, items in (("dense", dense), ("sparse", sparse)):
            for rank, item in enumerate(items):
                key = str(item["id"])
                if key not in fused:
                    fused[key] = dict(item)
                    # RRF puro: el score del motor ya trae el peso de confianza
                    # aplicado; se descarta para no ponderarlo dos veces.
                    fused[key]["score"] = 0.0
                entry = fused[key]
                entry[f"{source}_rank"] = rank
                entry["score"] += 1.0 / (_RRF_K + rank + 1)
        ranked = sorted(fused.values(), key=lambda item: item["score"], reverse=True)
        return self._apply_trust_and_recency(ranked, top_k, **options)

    def graph_traverse(
        self,
        collection: str,
        depth: int = 2,
        start: str | None = None,
        **kwargs: Any,
    ) -> list[dict[str, Any]]:
        """Recorre el grafo tipado de la coleccion (CSR o BFS por RecordId).

        Con ``start`` se hace BFS sobre las aristas del registro (RQL no admite
        ``TRAVERSE`` con ``WHERE``); sin ``start`` se usa el recorrido nativo
        ``TRAVERSE edges DEPTH n`` del motor. Los nodos en cuarentena se
        excluyen por defecto, igual que en el retrieval (OWASP ASI06).

        Args:
            collection: Coleccion destino.
            depth: Profundidad de recorrido (>= 1).
            start: ULID de inicio (opcional).
            **kwargs: ``allow_quarantined``, ``min_trust``, ``half_life_days``.

        Returns:
            Nodos alcanzables normalizados.
        """
        depth = max(1, int(depth))
        options = self._retrieval_options(kwargs, collection)
        if start:
            nodes = self._traverse_from(collection, start, depth)
        else:
            sql = f"SELECT * FROM {_safe_ident(collection)} TRAVERSE edges DEPTH {depth}"  # nosec B608
            try:
                rows = execute(self._handle, sql)
            except RuscadbError as exc:
                logger.warning("graph_traverse en '%s' fallo: %s", collection, exc)
                return []
            nodes = self._parse_rows(rows)
        for rank, item in enumerate(nodes):
            item.setdefault("score", 1.0 / (rank + 1))
        return self._apply_trust_and_recency(nodes, top_k=len(nodes), **options)

    def _traverse_from(self, collection: str, start: str, depth: int) -> list[dict[str, Any]]:
        """BFS sobre las aristas de un nodo usando ``get_record``.

        Args:
            collection: Coleccion destino.
            start: ULID del nodo de inicio.
            depth: Profundidad maxima.

        Returns:
            Nodos alcanzables (incluye el inicio).
        """
        visited: set[str] = set()
        frontier = [start]
        out: list[dict[str, Any]] = []
        for _ in range(depth):
            next_frontier: list[str] = []
            for rid in frontier:
                if rid in visited:
                    continue
                visited.add(rid)
                record = self.get_record(collection, rid)
                if not record:
                    continue
                out.append(self._record_to_item(record))
                for edge in (record.get("edges") or {}).get("out") or []:
                    target = edge.get("node")
                    if isinstance(target, str) and target not in visited:
                        next_frontier.append(target)
            frontier = next_frontier
            if not frontier:
                break
        return out

    def _record_to_item(self, record: dict[str, Any]) -> dict[str, Any]:
        """Normaliza un registro crudo del motor al formato de retrieval.

        Args:
            record: Registro devuelto por :meth:`get_record`.

        Returns:
            ``{id, text, metadata, raw}``.
        """
        scalars = record.get("scalars") or {}
        return {
            "id": self._unwrap_scalar(scalars.get("id")),
            "text": self._unwrap_scalar(scalars.get("text")) or "",
            "metadata": self._record_metadata(record),
            "raw": record,
        }
