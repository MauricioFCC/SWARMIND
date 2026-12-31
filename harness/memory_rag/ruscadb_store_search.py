"""Busquedas densas y binarias de RuscaDBStore (mixin SP-18)."""

from __future__ import annotations

import time
from typing import Any, cast

import numpy as np

from .ruscadb import RuscadbError, search_bq, search_filtered, search_quantized
from .ruscadb_store_shared import _safe_ident, _vector_literal, logger


class _SearchMixin:
    """Busquedas densas y binarias de RuscaDBStore (mixin SP-18)."""

    _handle: Any
    _caps: Any
    _cached_rows: Any
    _record_latency: Any
    _parse_rows: Any
    _matches_filters: Any
    _apply_trust_and_recency: Any
    _retrieval_options: Any
    _oversample_tuner: Any
    _record_to_item: Any
    _calibrate_bq: Any
    _calibration_rate: Any
    get_record: Any
    resolve_rid: Any
    _find_rid: Any
    _binary_queries: Any
    _binary_calibrations: Any

    def search(self, collection: str, query_vector: Any, top_k: int = 5, **kwargs: Any) -> list[dict[str, Any]]:
        """Busqueda densa KNN (HNSW) con gobernanza de confianza/recencia.

        Args:
            collection: Coleccion destino.
            query_vector: Vector de consulta.
            top_k: Numero de vecinos.
            **kwargs: ``allow_quarantined``, ``min_trust``, ``half_life_days``.

        Returns:
            Lista de ``{id, metadata, score, trust_tier}`` ordenada por cercania.
        """
        sql = (
            f"SELECT * FROM {_safe_ident(collection)} "  # nosec B608
            f"KNN embedding <|{int(top_k)}|> {_vector_literal(query_vector)}"
        )
        started = time.perf_counter()
        try:
            rows = self._cached_rows(sql, collection)
        except RuscadbError as exc:
            self._record_latency("search", started)
            logger.warning("search en '%s' fallo: %s", collection, exc)
            return []
        out = self._parse_rows(rows)
        out = [item for item in out if self._matches_filters(item, kwargs.get("filters"))]
        for rank, item in enumerate(out):
            item["score"] = 1.0 / (rank + 1)
        result = self._apply_trust_and_recency(out, top_k, **self._retrieval_options(kwargs, collection))
        self._record_latency("search", started)
        return cast(list[dict[str, Any]], result)

    def _binary_factor(self, collection: str, oversample: int | None) -> int:
        """Oversample efectivo: explicito o el ajustado por el tuner."""
        if oversample is not None:
            return int(oversample)
        return cast(int, self._oversample_tuner.value_for(collection))

    def _run_binary(
        self,
        collection: str,
        query: np.ndarray,
        top_k: int,
        factor: int,
    ) -> list[dict[str, Any]] | None:
        """Ejecuta ``search_bq``; None si el motor falla (para degradar)."""
        try:
            return search_bq(
                self._handle,
                collection,
                query,
                top_k=int(top_k),
                oversample=max(factor, 1),
            )
        except RuscadbError as exc:
            logger.warning(
                "search_binary en '%s' fallo (%s); fallback a KNN exacto",
                collection,
                exc,
            )
            return None

    def _binary_items(
        self,
        collection: str,
        hits: list[dict[str, Any]],
        factor: int,
    ) -> list[dict[str, Any]]:
        """Normaliza los hits binarios (resuelve RecordId -> registro)."""
        items: list[dict[str, Any]] = []
        for hit in hits:
            record = self._resolve_hit_record(collection, str(hit.get("id") or ""))
            if not record:
                continue
            item = self._record_to_item(record)
            distance = float(hit.get("distance", 0.0) or 0.0)
            item["distance"] = distance
            item["oversample"] = factor
            item["score"] = 1.0 / (1.0 + max(distance, 0.0))
            items.append(item)
        return items

    def _resolve_hit_record(self, collection: str, rid: str) -> dict[str, Any] | None:
        """Resuelve un RecordId (ULID) a su registro completo."""
        if not rid:
            return None
        record = self.get_record(collection, rid)
        if record:
            return cast(dict[str, Any], record)
        resolved = self.resolve_rid(collection, rid)
        return self.get_record(collection, resolved) if resolved else None

    def _should_calibrate(self, calibrate: bool | None) -> bool:
        """Decide si esta query entra en la muestra de calibracion."""
        import random

        enabled = self._calibrate_bq if calibrate is None else calibrate
        return bool(enabled and self._calibration_rate > 0 and random.random() < self._calibration_rate)

    def _binary_search_impl(
        self, collection: str, query_vector: Any, top_k: int,
        oversample: int | None, calibrate: bool | None, kwargs: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Implementa el flujo del KNN binario con fallback exacto.

        Args:
            collection: Coleccion destino.
            query_vector: Vector de consulta.
            top_k: Numero de resultados finales.
            oversample: Factor explicito o ``None`` para el tuner.
            calibrate: Fuerza/desactiva el muestreo.
            kwargs: Opciones de gobernanza originales.

        Returns:
            Lista de resultados normalizados.
        """
        options = self._retrieval_options(kwargs, collection)
        if not self._caps.get("ruscadb_search_bq"):
            logger.warning("search_binary: la DLL no exporta ruscadb_search_bq; KNN exacto")
            return self.search(collection, query_vector, top_k=top_k, **kwargs)
        factor = self._binary_factor(collection, oversample)
        query, hits = self._binary_query(collection, query_vector, top_k, factor)
        if hits is None or query is None:
            return self.search(collection, query_vector, top_k=top_k, **kwargs)
        return self._finish_binary(
            collection, query, top_k, hits, factor, calibrate, options,
        )

    def _finish_binary(
        self, collection: str, query: np.ndarray, top_k: int, hits: list[dict[str, Any]],
        factor: int, calibrate: bool | None, options: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Normaliza hits binarios, calibra y aplica gobernanza.

        Args:
            collection: Coleccion destino.
            query: Vector de consulta float32.
            top_k: Numero de resultados finales.
            hits: Hits crudos del motor binario.
            factor: Factor de oversample aplicado.
            calibrate: Fuerza/desactiva el muestreo.
            options: Opciones de gobernanza.

        Returns:
            Lista de resultados finales.
        """
        self._binary_queries += 1
        items = self._binary_items(collection, hits, factor)
        if self._should_calibrate(calibrate):
            self._calibrate_oversample(collection, query, top_k, items)
        return cast(list[dict[str, Any]], self._apply_trust_and_recency(items, top_k, **options))

    def search_binary(
        self,
        collection: str,
        query_vector: Any,
        top_k: int = 10,
        oversample: int | None = None,
        calibrate: bool | None = None,
        **kwargs: Any,
    ) -> list[dict[str, Any]]:
        """KNN binario RaBitQ (1 bit/dim) con rescore exacto float32.

        Usa ``ruscadb_search_bq``; si la DLL no lo expone degrada al KNN exacto
        con warning. El oversample se ajusta por carga real con
        ``OversampleTuner`` cuando ``calibrate`` esta activo.

        Args:
            collection: Coleccion destino.
            query_vector: Vector de consulta.
            top_k: Numero de resultados finales.
            oversample: Factor explicito; ``None`` usa el tuner por coleccion.
            calibrate: Fuerza/desactiva el muestreo; ``None`` usa el store.
            **kwargs: Opciones de gobernanza (``filters``/``trust``/``recency``).

        Returns:
            Lista de resultados con ``id``, ``text``, ``metadata`` y ``score``.
        """
        return self._binary_search_impl(
            collection, query_vector, top_k, oversample, calibrate, kwargs,
        )

    def search_quantized(self, collection: str, query_vector: Any, top_k: int = 10) -> list[dict[str, Any]]:
        """KNN cuantizado (RaBitQ en dos etapas) con fallback binario/exacto.

        Aprovecha ``ruscadb_search_quantized`` (SPEC-0181) cuando la DLL lo
        exporta; si no, usa el KNN binario y, en Ãºltimo caso, el exacto.
        """
        if not self._caps.get("ruscadb_search_quantized"):
            return self.search_binary(collection, query_vector, top_k=top_k)
        query = np.asarray(query_vector, dtype=np.float32).reshape(-1)
        try:
            hits = search_quantized(self._handle, collection, query, top_k=int(top_k))
        except RuscadbError as exc:
            logger.warning("search_quantized fallo: %s; fallback binario", exc)
            return self.search_binary(collection, query_vector, top_k=top_k)
        return self._binary_items(collection, hits, factor=1)

    def search_filtered(
        self,
        collection: str,
        query_vector: Any,
        allowed_ids: list[str],
        top_k: int = 10,
    ) -> list[dict[str, Any]]:
        """KNN filtrado (ACORN) restringido a ``allowed_ids`` (RecordId).

        Si la DLL no exporta el sÃ­mbolo, degrada al KNN exacto y filtra en
        Python por id; nunca devuelve registros fuera del conjunto permitido.
        """
        allowed = {str(item) for item in allowed_ids}
        if not allowed:
            return []
        if not self._caps.get("ruscadb_search_filtered"):
            exact = self.search(collection, query_vector, top_k=max(top_k, len(allowed)))
            return [item for item in exact if str(item.get("id")) in allowed][:top_k]
        query = np.asarray(query_vector, dtype=np.float32).reshape(-1)
        rids = [self._find_rid(collection, logical) or logical for logical in allowed]
        try:
            hits = search_filtered(self._handle, collection, query, rids, top_k=int(top_k))
        except RuscadbError as exc:
            logger.warning("search_filtered fallo: %s; fallback exacto", exc)
            exact = self.search(collection, query_vector, top_k=max(top_k, len(allowed)))
            return [item for item in exact if str(item.get("id")) in allowed][:top_k]
        return self._binary_items(collection, hits, factor=1)

    def search_adaptive(
        self,
        collection: str,
        query_vector: Any,
        top_k: int = 10,
        *,
        strategy: str = "exact",
        allowed_ids: list[str] | None = None,
        oversample: int | None = None,
    ) -> list[dict[str, Any]]:
        """Selecciona la estrategia de bÃºsqueda por polÃ­tica explÃ­cita.

        ``strategy``: ``exact``, ``binary``, ``quantized`` o ``filtered``.
        ``filtered`` exige ``allowed_ids``; el caller decide con el benchmark
        ``scripts/bench_ruscadb_search.py`` (recall/latencia) quÃ© estrategia usar.
        """
        selected = "filtered" if allowed_ids else strategy
        if selected == "filtered":
            return self.search_filtered(collection, query_vector, allowed_ids or [], top_k)
        if selected == "binary":
            return self.search_binary(collection, query_vector, top_k=top_k, oversample=oversample)
        if selected == "quantized":
            return self.search_quantized(collection, query_vector, top_k=top_k)
        return self.search(collection, query_vector, top_k=top_k)

    def _binary_query(
        self,
        collection: str,
        query_vector: Any,
        top_k: int,
        factor: int,
    ) -> tuple[np.ndarray | None, list[dict[str, Any]] | None]:
        """Prepara la query y ejecuta ``search_bq`` (None si falla)."""
        query = np.asarray(query_vector, dtype=np.float32).reshape(-1)
        return query, self._run_binary(collection, query, top_k, factor)

    def _calibrate_oversample(
        self,
        collection: str,
        query: np.ndarray,
        top_k: int,
        binary_items: list[dict[str, Any]],
    ) -> None:
        """Muestrea recall@k frente al KNN exacto y ajusta el oversample.

        Args:
            collection: Coleccion consultada.
            query: Vector de consulta.
            top_k: Resultados comparados.
            binary_items: Resultados del KNN binario ya normalizados.
        """
        exact = self.search(collection, query.tolist(), top_k=top_k)
        if not exact:
            return
        exact_ids = {str(item.get("id")) for item in exact}
        binary_ids = {str(item.get("id")) for item in binary_items}
        recall = len(exact_ids & binary_ids) / max(len(exact_ids), 1)
        self._binary_calibrations += 1
        self._oversample_tuner.observe(collection, recall)

    def binary_search_stats(self) -> dict[str, Any]:
        """Telemetria del KNN binario (consultas, calibraciones, tuner).

        Returns:
            ``{queries, calibrations, tuner}``.
        """
        return {
            "queries": self._binary_queries,
            "calibrations": self._binary_calibrations,
            "tuner": self._oversample_tuner.stats(),
        }
