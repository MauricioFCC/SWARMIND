"""Helpers internos de ``SemanticCache`` extraidos de ``core.py``.

Mixin privado con inicializacion de estado, construccion/insercion de
entradas y purga de expiradas. Mantiene la logica exacta de ``core.py``
y ayuda a respetar el limite AGR de 500 lineas por modulo.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

import numpy as np

from ..cache_threshold import AdaptiveThreshold
from ..lance_vector_store import LanceVectorStore
from .constants import COLLECTION_SEMANTIC_CACHE
from .models import CacheEntry

logger = logging.getLogger("harness.memory_rag.semantic_cache")


class _SemanticCacheCoreHelpersMixin:
    """Metodos privados de ``SemanticCache`` para init, set y purga."""

    _default_ttl: int
    _dataset_version: str
    _native_lance: Callable[[], Any]
    _default_embedding: Callable[..., Any]
    _maybe_sweep: Callable[[], None]
    _persistent_cache: Callable[[], Any]
    _is_expired: Callable[[str, int], bool]

    def _initialize_state(
        self, vector_store: LanceVectorStore | None, threshold: float,
        default_ttl: int, embedding_fn: Callable[[str], np.ndarray] | None,
        dataset_version: str, fail_closed: bool, adaptive_threshold: bool,
    ) -> None:
        """Inicializa atributos internos, stats y umbral adaptativo.

        Args:
            vector_store: Store vectorial o None; threshold: umbral inicial.
            default_ttl: TTL por defecto; embedding_fn: embedding o None.
            dataset_version: Version; fail_closed: politica; adaptive_threshold: bool.
        """
        self._store = vector_store or LanceVectorStore(allow_fallback=True)
        self._threshold = threshold
        self._default_ttl = default_ttl
        self._embedding_fn = embedding_fn or self._default_embedding
        self._dataset_version = dataset_version
        self._fail_closed = fail_closed
        self._adaptive = (
            AdaptiveThreshold(base=threshold, store=self._store)
            if adaptive_threshold
            else None
        )
        self._sets_since_sweep = 0
        self._stats: dict[str, Any] = {
            "hits": 0, "misses": 0, "sets": 0,
            "expired": 0, "total_requests": 0,
        }

    def _insert_cache_entry(
        self, prompt_hash: str, prompt: str, response: str, agent_role: str,
        ttl_seconds: int, metadata: dict[str, Any] | None, now: str,
    ) -> bool:
        """Inserta la entrada en el store y sincroniza el fallback persistente.

        Args:
            prompt_hash: Hash del prompt; prompt: prompt original.
            response: Respuesta del LLM; agent_role: rol del agente.
            ttl_seconds: TTL efectivo; metadata: metadatos adicionales.
            now: Timestamp ISO.
        Returns:
            True si la insercion fue exitosa.
        """
        meta = self._build_lancedb_meta(
            prompt_hash, prompt, response, agent_role, ttl_seconds, metadata, now,
        )
        try:
            vec = self._embedding_fn(prompt).reshape(1, -1)
            self._store.insert(COLLECTION_SEMANTIC_CACHE, vec, [meta])
            self._persist_entry(prompt_hash, response, ttl_seconds, metadata)
            logger.debug(
                "SemanticCache SET (hash=%s, agent=%s, len=%d chars)",
                prompt_hash[:8], agent_role, len(response),
            )
            self._maybe_sweep()
            return True
        except Exception as exc:  # noqa: BLE001
            logger.warning("SemanticCache set failed: %s", exc)
            return False

    def _build_lancedb_meta(
        self, prompt_hash: str, prompt: str, response: str, agent_role: str,
        ttl_seconds: int, metadata: dict[str, Any] | None, now: str,
    ) -> dict[str, Any]:
        """Construye la metadata de una entrada para LanceDB.

        Args:
            prompt_hash: Hash del prompt; prompt: prompt original.
            response: Respuesta; agent_role: rol del agente.
            ttl_seconds: TTL; metadata: metadatos; now: timestamp ISO.
        Returns:
            Diccionario de metadata listo para insertar.
        """
        entry = CacheEntry(
            prompt_hash=prompt_hash, prompt_text=prompt, response=response,
            agent_role=agent_role, created_at=now, last_accessed=now,
            ttl_seconds=ttl_seconds, metadata=metadata or {},
        )
        meta = entry.to_dict()
        meta["response"] = response
        meta["prompt_text_short"] = prompt[:200]
        meta["dataset_version"] = self._dataset_version
        meta["verified"] = bool((metadata or {}).get("verified", False))
        return meta

    def _persist_entry(
        self,
        prompt_hash: str,
        response: str,
        ttl_seconds: int,
        metadata: dict[str, Any] | None,
    ) -> None:
        """Sincroniza la entrada con el cache persistente si aplica.

        Args:
            prompt_hash: Hash del prompt.
            response: Respuesta almacenada.
            ttl_seconds: TTL efectivo.
            metadata: Metadatos adicionales.
        """
        persistent = self._persistent_cache()
        if persistent is None or self._native_lance() is not None:
            return
        setter = getattr(persistent, "semantic_cache_set", None)
        if not callable(setter):
            return
        setter(
            prompt_hash, response, ttl_seconds,
            {
                "dataset_version": self._dataset_version,
                "verified": bool((metadata or {}).get("verified", False)),
            },
        )

    def _purge_persistent_expired(self, persistent: Any) -> int:
        """Purga expiradas en el fallback persistente.

        Args:
            persistent: Cache persistente con ``semantic_cache_purge_expired``.

        Returns:
            Numero de entradas eliminadas.
        """
        purger = getattr(persistent, "semantic_cache_purge_expired", None)
        if not callable(purger):
            return 0
        return int(purger(self._default_ttl) or 0)

    def _purge_expired_entries(self) -> int:
        """Purga expiradas en LanceDB nativo o en el fallback en memoria.

        Returns:
            Numero de entradas eliminadas.
        """
        db = self._native_lance()
        if db is not None:
            return self._purge_expired_native(db)
        return self._purge_expired_memory()

    def _purge_expired_native(self, db: Any) -> int:
        """Elimina entradas expiradas desde una tabla LanceDB nativa.

        Args:
            db: Conexion LanceDB nativa.

        Returns:
            Numero de entradas eliminadas.
        """
        tbl = db.open_table(COLLECTION_SEMANTIC_CACHE)
        all_entries = tbl.search().limit(100000).to_list()
        removed = 0
        for entry in all_entries:
            created_at = entry.get("created_at", "")
            ttl = entry.get("ttl_seconds", self._default_ttl)
            if self._is_expired(created_at, ttl):
                prompt_hash = entry.get("prompt_hash", "")
                if prompt_hash:
                    tbl.delete(f"prompt_hash = '{prompt_hash}'")
                    removed += 1
        return removed

    def _purge_expired_memory(self) -> int:
        """Elimina entradas expiradas del fallback en memoria.

        Returns:
            Numero de entradas eliminadas.
        """
        col = getattr(self._store, "_mem_collections", {}).get(
            COLLECTION_SEMANTIC_CACHE
        )
        if not col:
            return 0
        to_delete = [
            key for key, item in col.items.items()
            if self._is_expired(
                item.metadata.get("created_at", ""),
                item.metadata.get("ttl_seconds", self._default_ttl),
            )
        ]
        for key in to_delete:
            del col.items[key]
        return len(to_delete)
