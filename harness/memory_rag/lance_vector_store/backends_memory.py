"""Mixin de backend in-memory para ``LanceVectorStore``.

Submodulo de ``backends.py`` (SP-18): metodos privados del backend en
memoria extraidos mecanicamente; ``backends.py`` los re-exporta.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

import numpy as np

from .exceptions import CollectionNotFoundError
from .models import _Collection, _StoredItem


class _MemoryBackendMixin:
    """Metodos privados de backend in-memory para ``LanceVectorStore``."""

    _mem_collections: dict[str, _Collection]
    _embedding_dim: int

    def _insert_memory(
        self,
        collection: str,
        vectors: np.ndarray,
        metadata: list[dict[str, Any]],
        now: str,
    ) -> list[str]:
        """Inserta vectores en el store in-memory (helper de ``insert``)."""
        col = self._get_or_create_mem_collection(collection)
        ids: list[str] = []
        for i in range(vectors.shape[0]):
            rid = str(uuid.uuid4())
            ids.append(rid)
            col.items[rid] = _StoredItem(
                id=rid,
                vector=vectors[i],
                metadata=metadata[i],
                created_at=now,
            )
        col.last_updated = now

        self._embedding_dim = max(self._embedding_dim, vectors.shape[1])

        return ids

    def _get_or_create_mem_collection(self, name: str) -> _Collection:
        """Ensure in-memory collection exists; create on demand."""
        if name not in self._mem_collections:
            self._mem_collections[name] = _Collection(
                name=name,
                schema_def={},
                last_updated=datetime.now(UTC).isoformat(),
            )
        return self._mem_collections[name]

    def _update_records_memory(
        self,
        collection: str,
        filters: dict[str, Any],
        updates: dict[str, Any],
    ) -> int:
        """Actualiza registros in-memory (helper de ``update_records``)."""
        if collection not in self._mem_collections:
            raise CollectionNotFoundError(
                f"Collection '{collection}' not found in memory store."
            )

        col = self._mem_collections[collection]
        count = 0
        now = datetime.now(UTC).isoformat()

        for item in col.items.values():
            match = all(
                item.metadata.get(k) == v for k, v in filters.items()
            )
            if match:
                item.metadata.update(updates)
                item.metadata["updated_at"] = now
                count += 1

        if count > 0:
            col.last_updated = now

        return count

    def _search_memory(
        self,
        collection: str,
        query_vector: np.ndarray,
        top_k: int,
        filters: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        """Busqueda por similitud in-memory (helper de ``search``)."""
        if collection not in self._mem_collections:
            raise CollectionNotFoundError(
                f"Collection '{collection}' not found in memory store."
            )
        col = self._mem_collections[collection]
        if not col.items:
            return []
        candidates = self._filter_memory_candidates(list(col.items.values()), filters)
        if not candidates:
            return []
        ranked = self._rank_memory_candidates(candidates, query_vector, top_k)
        if ranked is None:
            return []
        return self._build_memory_results(candidates, *ranked)

    @staticmethod
    def _filter_memory_candidates(
        candidates: list[_StoredItem], filters: dict[str, Any] | None
    ) -> list[_StoredItem]:
        """Filtra candidatos in-memory por igualdad de metadatos.

        Args:
            candidates: Items candidatos originales.
            filters: Mapa campo -> valor esperado o None.

        Returns:
            Lista de items que cumplen los filtros.
        """
        if not filters:
            return candidates
        return [
            item
            for item in candidates
            if all(item.metadata.get(k) == v for k, v in filters.items())
        ]

    def _rank_memory_candidates(
        self,
        candidates: list[_StoredItem],
        query_vector: np.ndarray,
        top_k: int,
    ) -> tuple[np.ndarray, np.ndarray] | None:
        """Calcula indices y similitudes top-k de los candidatos.

        Args:
            candidates: Items candidatos filtrados.
            query_vector: Vector de consulta.
            top_k: Numero maximo de resultados.

        Returns:
            Tupla (top_indices, sims) o None si no hay vectores validos.
        """
        vectors = np.array([c.vector for c in candidates if c.vector is not None])
        if vectors.size == 0:
            return None
        if vectors.shape[0] >= 10000:
            from harness.gpu_optimize import gpu_similarity_search
            gpu_results = gpu_similarity_search(query_vector, vectors, top_k=top_k)
            top_indices = np.array([r[0] for r in gpu_results])
            sims = np.array([r[1] for r in gpu_results])
            return top_indices, sims
        q_norm = query_vector / (np.linalg.norm(query_vector) + 1e-12)
        sims = vectors @ q_norm
        return np.argsort(sims)[-top_k:][::-1], sims

    @staticmethod
    def _build_memory_results(
        candidates: list[_StoredItem],
        top_indices: np.ndarray,
        sims: np.ndarray,
    ) -> list[dict[str, Any]]:
        """Construye los dicts de resultado para los indices top-k.

        Args:
            candidates: Items candidatos filtrados.
            top_indices: Indices de los mejores candidatos.
            sims: Similitudes alineadas con los indices.

        Returns:
            Lista de dicts {id, score, metadata, created_at}.
        """
        results: list[dict[str, Any]] = []
        for idx in top_indices:
            item = candidates[idx]
            results.append(
                {
                    "id": item.id,
                    "score": float(sims[idx]),
                    "metadata": item.metadata,
                    "created_at": item.created_at,
                }
            )
        return results

    def _stats_memory(self, name: str) -> dict[str, Any]:
        """Estadisticas de una coleccion in-memory (helper de ``get_collection_stats``)."""
        if name not in self._mem_collections:
            raise CollectionNotFoundError(
                f"Collection '{name}' not found in memory store."
            )
        col = self._mem_collections[name]
        return {
            "name": name,
            "item_count": len(col.items),
            "schema": col.schema_def,
            "last_updated": col.last_updated,
        }
