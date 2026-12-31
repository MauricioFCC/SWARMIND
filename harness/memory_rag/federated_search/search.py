"""Busqueda federada paralela (extraccion mecanica).

Mixin privado con el metodo principal `search` (busqueda en paralelo,
normalizacion, MMR, cache) y la busqueda individual por backend.
"""
from __future__ import annotations

import logging
import time
from concurrent.futures import as_completed
from typing import Any, Self

from harness.memory_rag.vector_store_adapter import (
    SearchResult,
    VectorStoreAdapter,
)

from .constants import DEFAULT_TOP_K_PER_BACKEND
from .models import FederatedResult

logger = logging.getLogger(__name__)


class _SearchMixin:
    """Busqueda federada usada por FederatedVectorSearch."""
    def search(
        self, vector: list[float], collection: str, top_k: int = 5,
        top_k_per_backend: int | None = None, filters: dict[str, Any] | None = None,
        use_mmr: bool = True, mmr_lambda: float | None = None,
    ) -> list[FederatedResult]:
        """Busqueda vectorial federada con fusion, MMR y cache.

        Raises:
            ValueError: Si vector esta vacio o collection es invalida.
        """
        self._validate_search_args(vector, collection)
        self._stats["total_requests"] += 1
        start_time = time.perf_counter()
        per_backend, mmr_eff = self._resolve_search_params(top_k, top_k_per_backend, mmr_lambda)
        cache_key = self._make_cache_key(vector, collection, top_k, filters, use_mmr, mmr_eff)
        cached = self._lookup_cache(cache_key, collection, start_time)
        if cached is not None:
            return cached
        self._stats["cache_misses"] += 1
        if not self._backends:
            return self._no_backends_result()
        raw = self._run_parallel_search(vector, collection, per_backend, filters)
        if not raw:
            return self._empty_search_result(collection, start_time)
        normalized = self._normalize_scores(raw)
        final = self._select_final_results(normalized, vector, mmr_eff, top_k, use_mmr)
        self._cache.set(cache_key, final)
        self._record_completion(collection, len(raw), len(final), start_time)
        return final

    @staticmethod
    def _validate_search_args(vector: list[float], collection: str) -> None:
        """Valida vector no vacio y collection como string no vacio."""
        if not vector or len(vector) == 0:
            raise ValueError(
                "El vector de consulta no puede estar vacio. "
                "WHY: no se puede buscar sin representacion vectorial. "
                "WHERE: FederatedVectorSearch.search"
            )
        if not collection or not isinstance(collection, str):
            raise ValueError(
                f"collection debe ser un string no vacio, recibido: {collection}. "
                "WHERE: FederatedVectorSearch.search"
            )

    def _resolve_search_params(
        self, top_k: int, top_k_per_backend: int | None,
        mmr_lambda: float | None,
    ) -> tuple[int, float]:
        """Resuelve top_k por backend y lambda MMR efectivos."""
        effective_top_k_per_backend = (
            top_k_per_backend if top_k_per_backend is not None
            else max(DEFAULT_TOP_K_PER_BACKEND, top_k * 2)
        )
        effective_mmr_lambda = (
            mmr_lambda if mmr_lambda is not None else self._mmr_lambda
        )
        return effective_top_k_per_backend, effective_mmr_lambda

    def _lookup_cache(
        self, cache_key: str, collection: str, start_time: float,
    ) -> list[FederatedResult] | None:
        """Busca en cache y registra el hit si existe."""
        cached: list[FederatedResult] | None = self._cache.get(cache_key)
        if cached is None:
            return None
        self._stats["cache_hits"] += 1
        elapsed = (time.perf_counter() - start_time) * 1000
        self._stats["total_latency_ms"] += elapsed
        logger.debug(
            "FederatedSearch CACHE HIT (collection=%s, cache_key=%s, %.1fms)",
            collection, cache_key[:12], elapsed,
        )
        return cached

    def _no_backends_result(self) -> list[FederatedResult]:
        """Loguea aviso y retorna lista vacia si no hay backends."""
        logger.warning(
            "No hay backends disponibles para la busqueda. "
            "WHERE: FederatedVectorSearch.search. "
            "Retornando lista vacia."
        )
        return []

    def _submit_backend_searches(
        self, vector: list[float], collection: str,
        top_k_per_backend: int, filters: dict[str, Any] | None,
    ) -> dict[Any, str]:
        """Envia busquedas a todos los backends y mapea futuros a nombres."""
        futures: dict[Any, str] = {}
        for name, adapter in self._backends.items():
            future = self._executor.submit(
                self._search_backend,
                backend_name=name,
                adapter=adapter,
                vector=vector,
                collection=collection,
                top_k=top_k_per_backend,
                filters=filters,
            )
            futures[future] = name
        return futures

    def _run_parallel_search(
        self, vector: list[float], collection: str,
        top_k_per_backend: int, filters: dict[str, Any] | None,
    ) -> list[FederatedResult]:
        """Ejecuta busquedas paralelas y recolecta resultados."""
        raw_results: list[FederatedResult] = []
        futures = self._submit_backend_searches(
            vector, collection, top_k_per_backend, filters,
        )
        for future in as_completed(futures):
            backend_name = futures[future]
            try:
                backend_results = future.result()
                raw_results.extend(backend_results)
                logger.debug(
                    "Backend '%s' retorno %d resultados",
                    backend_name, len(backend_results),
                )
            except Exception as exc:  # noqa: BLE001
                self._log_backend_error(backend_name, exc)
        return raw_results

    @staticmethod
    def _log_backend_error(backend_name: str, exc: Exception) -> None:
        """Loguea error de un backend omitiendo su resultado."""
        logger.error(
            "Fallo busqueda en backend '%s': %s. "
            "WHY: error interno del adaptador o conexion. "
            "WHERE: FederatedVectorSearch.search (as_completed). "
            "El resultado de este backend se omite.",
            backend_name, exc,
        )

    def _empty_search_result(
        self, collection: str, start_time: float,
    ) -> list[FederatedResult]:
        """Registra latencia y avisa si ningun backend devolvio resultados."""
        elapsed = (time.perf_counter() - start_time) * 1000
        self._stats["total_latency_ms"] += elapsed
        logger.warning(
            "Ningun backend retorno resultados (collection=%s). "
            "WHERE: FederatedVectorSearch.search",
            collection,
        )
        return []

    def _select_final_results(
        self, normalized: list[FederatedResult], vector: list[float],
        lambda_param: float, top_k: int, use_mmr: bool,
    ) -> list[FederatedResult]:
        """Aplica MMR o truncado por score segun configuracion."""
        if use_mmr:
            return self._mmr_rerank(
                results=normalized,
                query_vector=vector,
                lambda_param=lambda_param,
                top_k=top_k,
            )
        sorted_results = sorted(normalized, key=lambda r: r.score, reverse=True)
        return sorted_results[:top_k]

    def _record_completion(
        self, collection: str, raw_count: int, final_count: int, start_time: float,
    ) -> None:
        """Actualiza latencia y registra el resumen de la busqueda."""
        elapsed = (time.perf_counter() - start_time) * 1000
        self._stats["total_latency_ms"] += elapsed
        logger.debug(
            "FederatedSearch completada: collection=%s, "
            "candidates=%d, final=%d, backends=%d, %.1fms",
            collection, raw_count, final_count, len(self._backends), elapsed,
        )

    def _search_backend(
        self,
        backend_name: str,
        adapter: VectorStoreAdapter,
        vector: list[float],
        collection: str,
        top_k: int,
        filters: dict[str, Any] | None,
    ) -> list[FederatedResult]:
        """Ejecuta busqueda en un backend y convierte resultados a FederatedResult.

        Args:
            backend_name: Nombre identificador del backend.
            adapter: Instancia del adaptador VectorStoreAdapter.
            vector: Vector de consulta.
            collection: Nombre de la coleccion.
            top_k: Maximo resultados a solicitar.
            filters: Filtros de metadatos.
        Returns:
            Lista de FederatedResult desde este backend.
        Raises:
            RuntimeError: Si falla la operacion en el backend.
        """
        try:
            results: list[SearchResult] = adapter.search(
                collection=collection, vector=vector, top_k=top_k, filters=filters,
            )
        except Exception as exc:
            raise self._backend_runtime_error(backend_name, collection, exc) from exc
        return self._to_federated(backend_name, results)

    @staticmethod
    def _backend_runtime_error(
        backend_name: str, collection: str, exc: Exception
    ) -> RuntimeError:
        """Construye el RuntimeError de fallo de backend con contexto.

        Args:
            backend_name: Nombre identificador del backend.
            collection: Nombre de la coleccion buscada.
            exc: Excepcion original del adaptador.

        Returns:
            ``RuntimeError`` con mensaje WHAT/WHY/WHERE.
        """
        return RuntimeError(
            f"Error en backend '{backend_name}' buscando en coleccion "
            f"'{collection}': {exc}. "
            f"WHY: fallo en VectorStoreAdapter.search. "
            f"WHERE: FederatedVectorSearch._search_backend"
        )

    @staticmethod
    def _to_federated(
        backend_name: str, results: list[SearchResult]
    ) -> list[FederatedResult]:
        """Convierte resultados de un adaptador a ``FederatedResult``.

        Args:
            backend_name: Nombre del backend de origen.
            results: Resultados crudos del adaptador.

        Returns:
            Lista de ``FederatedResult`` etiquetados con el backend.
        """
        federated: list[FederatedResult] = []
        for r in results:
            federated.append(
                FederatedResult(
                    id=r.id,
                    score=r.score,
                    payload=r.payload,
                    backend=backend_name,
                    vector=r.vector,
                )
            )
        return federated

    def get_backends(self) -> list[str]:
        """Retorna los nombres de los backends registrados.

        Returns:
            Lista de strings con nombres de backend.
        """
        return list(self._backends.keys())

    def get_available_backends(self) -> list[str]:
        """Retorna los nombres de los backends disponibles.

        Returns:
            Lista de strings con los nombres de backends activos.
        """
        return list(self._backends.keys())

    def get_stats(self) -> dict[str, Any]:
        """Retorna estadisticas acumuladas del buscador federado.

        Returns:
            Dict con metricas: total_requests, cache_hits, cache_misses,
            hit_rate, backends_available, backends_total, avg_latency_ms.
        """
        stats = dict(self._stats)
        total = stats.get("total_requests", 1)
        hits = stats.get("cache_hits", 0)
        stats["hit_rate"] = round(hits / max(total, 1), 3)
        total_ms = stats.get("total_latency_ms", 0.0)
        stats["avg_latency_ms"] = round(
            total_ms / max(total, 1), 1
        )
        return stats

    def close(self) -> None:
        """Libera recursos del pool de threads y backends.

        Debe llamarse al finalizar para limpiar correctamente.
        El objeto no debe reutilizarse despues de cerrarlo.
        """
        self._executor.shutdown(wait=True, cancel_futures=False)
        logger.info(
            "FederatedVectorSearch cerrado. "
            "Estadisticas finales: %s", self.get_stats(),
        )

    def __enter__(self) -> Self:
        """Soporte para context manager (with statement)."""
        return self

    def __exit__(self, *args: object) -> None:
        """Cierra recursos al salir del context manager."""
        self.close()
