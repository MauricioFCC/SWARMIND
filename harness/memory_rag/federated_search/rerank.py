"""Re-ranking MMR y normalizacion de scores (extraccion mecanica).

Mixin privado con normalizacion min-max por backend, Maximum
Marginal Relevance, similitud entre items y generacion de cache key.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from .models import FederatedResult


class _RerankMixin:
    """Re-ranking MMR y normalizacion para FederatedVectorSearch."""
    @staticmethod
    def _normalize_scores(results: list[FederatedResult]) -> list[FederatedResult]:
        """Normaliza puntuaciones con min-max scaling independiente por backend.

        Cada backend puede tener escalas de puntuacion diferentes:
        - LanceDB: distancia L2 (0 = identico, valores positivos).
        - Chroma: score = 1 - distancia (0 a 1).
        - Qdrant: cosine similarity (-1 a 1).

        El scaling transforma cada grupo al rango [0, 1] donde 1 es el mejor.

        Args:
            results: Lista de FederatedResult sin normalizar.

        Returns:
            Nueva lista con scores normalizados en [0, 1].
        """
        if not results:
            return results
        backend_scores: dict[str, list[tuple[int, float]]] = {}
        for idx, r in enumerate(results):
            backend_scores.setdefault(r.backend, []).append((idx, r.score))
        normalized = [_RerankMixin._copy_result(r) for r in results]
        for scores in backend_scores.values():
            _RerankMixin._scale_backend_scores(normalized, scores)
        return normalized

    @staticmethod
    def _copy_result(result: FederatedResult) -> FederatedResult:
        """Copia un resultado sin mutar el original.

        Args:
            result: Resultado a copiar.

        Returns:
            Nueva instancia de ``FederatedResult``.
        """
        return FederatedResult(
            id=result.id,
            score=result.score,
            payload=dict(result.payload),
            backend=result.backend,
            vector=result.vector[:] if result.vector is not None else None,
        )

    @staticmethod
    def _scale_backend_scores(
        normalized: list[FederatedResult],
        scores: list[tuple[int, float]],
    ) -> None:
        """Aplica min-max scaling en sitio a los resultados de un backend.

        Args:
            normalized: Lista de resultados a mutar.
            scores: Pares ``(indice, score)`` del mismo backend.
        """
        values = [s[1] for s in scores]
        if not values:
            return
        min_val = min(values)
        max_val = max(values)
        range_val = max_val - min_val
        if range_val < 1e-12:
            for idx, _ in scores:
                normalized[idx].score = 1.0
        else:
            for idx, val in scores:
                normalized[idx].score = (val - min_val) / range_val

    @staticmethod
    def _mmr_rerank(
        results: list[FederatedResult], query_vector: list[float],
        lambda_param: float, top_k: int,
    ) -> list[FederatedResult]:
        """Re-ranking por Maximum Marginal Relevance (MMR).

        Balancea relevancia contra diversidad y retorna hasta top_k items.
        """
        if not results or top_k <= 0:
            return []
        if lambda_param >= 1.0:
            return sorted(results, key=lambda r: r.score, reverse=True)[:top_k]
        if len(results) <= 1 or top_k <= 1:
            return [max(results, key=lambda r: r.score)]
        query_norm = _RerankMixin._normalize_query(query_vector)
        item_vectors = _RerankMixin._prepare_item_vectors(results)
        relevance = _RerankMixin._compute_relevance(results, item_vectors, query_norm)
        indices = _RerankMixin._select_mmr_indices(
            results, relevance, item_vectors, lambda_param, top_k,
        )
        return [results[i] for i in indices]

    @staticmethod
    def _normalize_query(query_vector: list[float]) -> np.ndarray:
        """Normaliza el vector de consulta a norma unitaria."""
        query_np = np.array(query_vector, dtype=np.float64)
        return query_np / (np.linalg.norm(query_np) + 1e-12)

    @staticmethod
    def _prepare_item_vectors(
        results: list[FederatedResult],
    ) -> list[np.ndarray | None]:
        """Normaliza vectores de items o usa None como fallback."""
        item_vectors: list[np.ndarray | None] = []
        for r in results:
            if r.vector is not None and len(r.vector) > 0:
                v = np.array(r.vector, dtype=np.float64)
                norm = np.linalg.norm(v)
                item_vectors.append(v / (norm + 1e-12) if norm > 0 else None)
            else:
                item_vectors.append(None)
        return item_vectors

    @staticmethod
    def _compute_relevance(
        results: list[FederatedResult],
        item_vectors: list[np.ndarray | None],
        query_norm: np.ndarray,
    ) -> list[float]:
        """Calcula relevancia al query (coseno o score como fallback)."""
        relevance: list[float] = []
        for r, vec in zip(results, item_vectors):
            if vec is not None:
                relevance.append(float(np.dot(vec, query_norm)))
            else:
                relevance.append(r.score)
        return relevance

    @staticmethod
    def _best_mmr_candidate(
        candidates: set[int], selected: list[int],
        results: list[FederatedResult], item_vectors: list[np.ndarray | None],
        relevance: list[float], lambda_param: float,
    ) -> int:
        """Elige el candidato con mayor puntuacion MMR."""
        best_idx = -1
        best_mmr = -float("inf")
        for i in candidates:
            mmr_score = lambda_param * relevance[i]
            max_sim = -1.0
            for j in selected:
                sim_ij = _RerankMixin._item_similarity(i, j, results, item_vectors)
                max_sim = max(max_sim, sim_ij)
            mmr_score -= (1.0 - lambda_param) * max_sim
            if mmr_score > best_mmr:
                best_mmr = mmr_score
                best_idx = i
        return best_idx

    @staticmethod
    def _select_mmr_indices(
        results: list[FederatedResult],
        relevance: list[float],
        item_vectors: list[np.ndarray | None],
        lambda_param: float, top_k: int,
    ) -> list[int]:
        """Selecciona indices MMR de forma greedy priorizando diversidad."""
        selected: list[int] = []
        candidates = set(range(len(results)))
        first_idx = max(candidates, key=lambda i: relevance[i])
        selected.append(first_idx)
        candidates.remove(first_idx)
        while len(selected) < top_k and candidates:
            best_idx = _RerankMixin._best_mmr_candidate(
                candidates, selected, results, item_vectors, relevance, lambda_param,
            )
            if best_idx < 0:
                break
            selected.append(best_idx)
            candidates.remove(best_idx)
        return selected

    @staticmethod
    def _item_similarity(
        i: int,
        j: int,
        results: list[FederatedResult],
        item_vectors: list[np.ndarray | None],
    ) -> float:
        """Calcula similitud en [0, 1] entre dos items.

        Usa cosine similarity si ambos tienen vector; si no, diferencia de scores.

        Args:
            i: Indice del primer item.
            j: Indice del segundo item.
            results: Lista completa de resultados.
            item_vectors: Vectores numpy normalizados o None.

        Returns:
            Similitud en [0, 1] donde 1 = identicos.
        """
        vec_i = item_vectors[i]
        vec_j = item_vectors[j]
        if vec_i is not None and vec_j is not None:
            return max(0.0, min(1.0, float(np.dot(vec_i, vec_j))))
        score_diff = abs(results[i].score - results[j].score)
        return max(0.0, 1.0 - score_diff)

    @staticmethod
    def _make_cache_key(
        vector: list[float],
        collection: str,
        top_k: int,
        filters: dict[str, Any] | None,
        use_mmr: bool,
        mmr_lambda: float,
    ) -> str:
        """Genera clave de cache deterministica a partir de los parametros.

        Args:
            vector: Vector de consulta.
            collection: Nombre de coleccion.
            top_k: Numero de resultados.
            filters: Filtros de metadatos.
            use_mmr: Si se aplico MMR.
            mmr_lambda: Factor lambda de MMR.

        Returns:
            Clave hash unica para el cache.
        """
        import hashlib
        material = _RerankMixin._cache_key_material(
            vector, collection, top_k, filters, use_mmr, mmr_lambda
        )
        return hashlib.sha256(material).hexdigest()

    @staticmethod
    def _cache_key_material(
        vector: list[float],
        collection: str,
        top_k: int,
        filters: dict[str, Any] | None,
        use_mmr: bool,
        mmr_lambda: float,
    ) -> bytes:
        """Serializa los parametros de busqueda a bytes estables para el hash.
        Args:
            vector: Vector de consulta.
            collection: Nombre de coleccion.
            top_k: Numero de resultados.
            filters: Filtros de metadatos.
            use_mmr: Si se aplico MMR.
            mmr_lambda: Factor lambda de MMR.

        Returns:
            Bytes concatenados que representan la solicitud.
        """
        vector_bytes = ",".join(f"{v:.6f}" for v in vector[:16]).encode("utf-8")
        filter_bytes = str(sorted((filters or {}).items())).encode("utf-8")
        return (
            vector_bytes
            + collection.encode("utf-8")
            + str(top_k).encode("utf-8")
            + filter_bytes
            + str(use_mmr).encode("utf-8")
            + f"{mmr_lambda:.4f}".encode()
        )
