"""Lectura normalizada y retrieval gobernado de RuscaDBStore (mixin SP-18)."""

from __future__ import annotations

import datetime as _dt
import json
import math
import time
from typing import Any, cast

from .ruscadb import RuscadbError, execute
from .ruscadb_store_shared import (
    _RRF_K,
    TRUST_TIER_WEIGHTS,
    _escape_literal,
    _safe_ident,
    logger,
)

_GOVERNANCE_COLUMNS = ("source", "trust_tier", "session_id", "derived_from", "write_gate_verdict")


def _decay_rate(half_life_days: float | None) -> float:
    """Calcula ln(2)/vida_media; 0.0 si no hay decaimiento.

    Args:
        half_life_days: Vida media en dias (None o <= 0 = sin decaimiento).

    Returns:
        Tasa de decaimiento por dia.
    """
    if half_life_days and float(half_life_days) > 0:
        return math.log(2.0) / float(half_life_days)
    return 0.0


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
        return [self._normalize_row(row) for row in (parsed or []) if isinstance(row, dict)]

    def _normalize_row(self, row: dict[str, Any]) -> dict[str, Any]:
        """Normaliza una fila RQL individual al formato de retrieval.

        Args:
            row: Fila cruda del motor.

        Returns:
            Registro con ``id``, ``text``, ``metadata``, ``created_at`` y ``raw``.
        """
        meta = self._coerce_metadata(row)
        for column in _GOVERNANCE_COLUMNS:
            value = self._unwrap_scalar(row.get(column))
            if isinstance(value, str) and value and column not in meta:
                meta[column] = value
        return {
            "id": self._unwrap_scalar(row.get("id")),
            "text": self._unwrap_scalar(row.get("text")) or "",
            "metadata": meta,
            "created_at": self._unwrap_scalar(row.get("created_at")),
            "raw": row,
        }

    def _coerce_metadata(self, row: dict[str, Any]) -> dict[str, Any]:
        """Convierte la metadata cruda de una fila en diccionario.

        Args:
            row: Fila cruda del motor.

        Returns:
            Metadata como dict (``{"raw": ...}`` o ``{"value": ...}`` si aplica).
        """
        meta = self._unwrap_scalar(row.get("metadata"))
        if isinstance(meta, str):
            try:
                return cast(dict[str, Any], json.loads(meta))
            except json.JSONDecodeError:
                return {"raw": meta}
        if isinstance(meta, dict):
            return meta
        return {"value": meta}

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
        self, items: list[dict[str, Any]], top_k: int, *,
        allow_quarantined: bool = False, min_trust: float = 0.0,
        half_life_days: float | None = None, include_evicted: bool = False,
        now: _dt.datetime | None = None,
    ) -> list[dict[str, Any]]:
        """Filtra por confianza y pondera por recencia el retrieval gobernado.

        Args:
            items: Resultados puntuados; top_k: maximo de resultados.
            allow_quarantined, min_trust, half_life_days, include_evicted: gobernanza.
            now: Instante de referencia (default UTC actual).
        Returns:
            Lista filtrada, re-puntuada y ordenada por score descendente.
        """
        reference = now or _dt.datetime.now(_dt.UTC)
        decay_rate = _decay_rate(half_life_days)
        kept: list[dict[str, Any]] = []
        for item in items:
            governed = self._govern_item(
                item, reference=reference, decay_rate=decay_rate,
                allow_quarantined=allow_quarantined, min_trust=min_trust,
                include_evicted=include_evicted,
            )
            if governed is not None:
                kept.append(governed)
        kept.sort(key=lambda entry: entry.get("score", 0.0), reverse=True)
        return kept[:top_k]

    def _govern_item(
        self, item: dict[str, Any], *, reference: _dt.datetime, decay_rate: float,
        allow_quarantined: bool, min_trust: float, include_evicted: bool,
    ) -> dict[str, Any] | None:
        """Aplica confianza y recencia a un resultado; None si se excluye.

        Args:
            item: Resultado puntuado; reference: instante UTC; decay_rate: tasa.
            allow_quarantined, min_trust, include_evicted: opciones de gobernanza.
        Returns:
            El item mutado con pesos, o None si queda excluido.
        """
        raw_meta = item.get("metadata")
        meta: dict[str, Any] = raw_meta if isinstance(raw_meta, dict) else {}
        if meta.get("evicted") and not include_evicted:
            logger.debug("retrieval: entrada evacuada excluida id=%s", item.get("id"))
            return None
        tier = str(meta.get("trust_tier") or "user_stated")
        weight = TRUST_TIER_WEIGHTS.get(tier, TRUST_TIER_WEIGHTS["external"])
        if tier == "quarantined" and not allow_quarantined:
            logger.debug("retrieval: entrada en cuarentena excluida id=%s", item.get("id"))
            return None
        if weight < min_trust:
            return None
        recency = self._recency_weight(item, meta, reference, decay_rate)
        base = float(item.get("score", 0.0))
        item.update(trust_tier=tier, trust_weight=weight,
                    recency_weight=recency, score=base * weight * recency)
        return item

    def _recency_weight(
        self,
        item: dict[str, Any],
        meta: dict[str, Any],
        reference: _dt.datetime,
        decay_rate: float,
    ) -> float:
        """Calcula el peso de recencia por ultimo acceso o creacion.

        Args:
            item: Resultado normalizado.
            meta: Metadata del resultado.
            reference: Instante de referencia UTC.
            decay_rate: Tasa de decaimiento (0 = sin decaimiento).

        Returns:
            Factor de recencia en (0, 1].
        """
        if decay_rate <= 0.0:
            return 1.0
        stamp = (
            meta.get("last_accessed")
            or item.get("last_accessed")
            or item.get("created_at")
            or meta.get("created_at")
        )
        age = self._age_days(stamp, reference)
        if age is None:
            return 1.0
        return math.exp(-decay_rate * age)

    def full_text_search(self, collection: str, query: str, top_k: int = 10, **kwargs: Any) -> list[dict[str, Any]]:
        """Busqueda FTS BM25 (``MATCH``) con gobernanza de confianza.

        Args:
            collection: Coleccion destino; query: consulta; top_k: maximo.
            **kwargs: ``filters``, ``allow_quarantined``, ``min_trust``, ``half_life_days``.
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

        Args:
            collection: Coleccion destino.
            query_vector: Vector de consulta.
            query_text: Texto de consulta (opcional).
            top_k: Numero de resultados fusionados.
            **kwargs: ``filters``, ``allow_quarantined``, ``min_trust``, ``half_life_days``.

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
        ranked = self._rrf_fuse(dense, sparse)
        return self._apply_trust_and_recency(ranked, top_k, **options)

    @staticmethod
    def _rrf_fuse(dense: list[dict[str, Any]], sparse: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Fusiona rankings denso y disperso con Reciprocal Rank Fusion.

        Args:
            dense: Resultados densos ya puntuados.
            sparse: Resultados dispersos ya puntuados.

        Returns:
            Lista deduplicada por id con score RRF y rangos por fuente.
        """
        fused: dict[str, dict[str, Any]] = {}
        for source, items in (("dense", dense), ("sparse", sparse)):
            for rank, item in enumerate(items):
                key = str(item["id"])
                if key not in fused:
                    fused[key] = dict(item)
                    fused[key]["score"] = 0.0
                entry = fused[key]
                entry[f"{source}_rank"] = rank
                entry["score"] += 1.0 / (_RRF_K + rank + 1)
        return sorted(fused.values(), key=lambda item: item["score"], reverse=True)

    def graph_traverse(
        self,
        collection: str,
        depth: int = 2,
        start: str | None = None,
        **kwargs: Any,
    ) -> list[dict[str, Any]]:
        """Recorre el grafo tipado de la coleccion (CSR o BFS por RecordId).

        Args:
            collection: Coleccion destino; depth: profundidad (>= 1).
            start: ULID de inicio (opcional; sin el usa TRAVERSE nativo).
            **kwargs: ``allow_quarantined``, ``min_trust``, ``half_life_days``.

        Returns:
            Nodos alcanzables normalizados.
        """
        depth = max(1, int(depth))
        options = self._retrieval_options(kwargs, collection)
        if start:
            nodes = self._traverse_from(collection, start, depth)
        else:
            rows = self._native_traverse(collection, depth)
            if rows is None:
                return []
            nodes = self._parse_rows(rows)
        for rank, item in enumerate(nodes):
            item.setdefault("score", 1.0 / (rank + 1))
        return self._apply_trust_and_recency(nodes, top_k=len(nodes), **options)

    def _native_traverse(self, collection: str, depth: int) -> Any:
        """Ejecuta el TRAVERSE nativo del motor; None si falla.

        Args:
            collection: Coleccion destino.
            depth: Profundidad de recorrido.

        Returns:
            Filas crudas del motor o None si la consulta falla.
        """
        sql = f"SELECT * FROM {_safe_ident(collection)} TRAVERSE edges DEPTH {depth}"  # nosec B608
        try:
            return execute(self._handle, sql)
        except RuscadbError as exc:
            logger.warning("graph_traverse en '%s' fallo: %s", collection, exc)
            return None

    def _traverse_from(self, collection: str, start: str, depth: int) -> list[dict[str, Any]]:
        """BFS sobre las aristas de un nodo usando ``get_record``.

        Args:
            collection: Coleccion destino; start: ULID inicio; depth: profundidad.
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
