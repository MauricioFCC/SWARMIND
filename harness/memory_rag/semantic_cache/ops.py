"""Helpers internos de ``SemanticCache`` (mixin).

Extraido mecanicamente de ``semantic_cache.py`` (regla AGR < 500 lineas).
Contiene los metodos privados de ``SemanticCache`` como mixin para que la
clase en ``core.py`` conserve la misma API sin cambios de logica ni firmas.
"""
from __future__ import annotations

import hashlib
import logging
from datetime import UTC, datetime
from typing import Any

from harness.common import fallback_embedding

from .constants import (
    COLLECTION_SEMANTIC_CACHE,
    DEFAULT_EMBEDDING_DIM,
)
from .models import CacheEntry
from .ops_helpers import _SemanticCacheOpsHelpersMixin
from .ops_schema import _SemanticCacheSchemaMixin

logger = logging.getLogger("harness.memory_rag.semantic_cache")


class _SemanticCacheOpsMixin(_SemanticCacheOpsHelpersMixin, _SemanticCacheSchemaMixin):
    """Metodos privados de ``SemanticCache`` (backend y utilidades)."""

    _default_ttl: int

    def _native_lance(self) -> Any:
        """Devuelve el ``_db`` de LanceDB si el store lo expone; si no, None.

        El cache no debe asumir un backend concreto (ADR-0098): RuscaDB, el
        default, no tiene ``_lancedb_available``/``_mem_collections``.
        """
        if getattr(self._store, "_lancedb_available", False):
            return getattr(self._store, "_db", None)
        return None

    def _persistent_cache(self) -> Any:
        """Devuelve el store si expone la API de cache persistente, o None."""
        if callable(getattr(self._store, "semantic_cache_get", None)):
            return self._store
        return None

    def _list_cache_entries(self) -> list[dict[str, Any]]:
        """Lista los metadatos de las entradas del cache (cualquier backend).

        Returns:
            Lista de dicts de metadata; las persistentes exponen ``prompt_hash``.
        """
        persistent = self._persistent_cache()
        if persistent is not None and self._native_lance() is None:
            return self._list_persistent_entries(persistent)
        try:
            return self._list_native_entries()
        except Exception as exc:  # noqa: BLE001
            logger.warning("semantic_cache: %s", exc)
        return []

    def _uses_lancedb_scores(self) -> bool:
        """Indica si los scores del store son distancias L2 (LanceDB)."""
        return self._native_lance() is not None

    def _normalize_similarity(self, raw_score: float) -> float:
        """Normalize raw score to a 0-1 similarity value (1 = identical).

        LanceDB usa L2 distance por defecto (0 = identical, higher = less similar),
        asi que convertimos: sim = 1/(1+L2).  L2=0 -> 1.0, L2=0.1 -> 0.91, ...

        El fallback in-memory usa cosine similarity (1 = identical, -1 = opposite),
        que se usa directamente (clamped a 0-1).
        """
        if self._uses_lancedb_scores():
            # LanceDB: raw_score is L2 distance -> convertir a similitud
            return 1.0 / (1.0 + raw_score)
        # In-memory: raw_score is cosine similarity -> clamp a [0, 1]
        return max(0.0, min(1.0, raw_score))

    @staticmethod
    def _hash_prompt(prompt: str) -> str:
        """Hash SHA-256 estable del prompt (sin version de dataset).

        Args:
            prompt: Texto a hashear.

        Returns:
            Hexadecimal SHA-256.
        """
        return hashlib.sha256(prompt.encode()).hexdigest()

    def _cache_key(self, prompt: str) -> str:
        """Clave del cache: version de dataset + prompt.

        Un bump de ``dataset_version`` cambia todas las claves y deja de servir
        respuestas de la version anterior sin escanear la tabla.

        Args:
            prompt: Prompt normalizado del agente.

        Returns:
            SHA-256 hexadecimal de ``<version>\\n<prompt>``.
        """
        version = str(getattr(self, "_dataset_version", "") or "")
        return self._hash_prompt(f"{version}\n{prompt}")

    def _search_exact(
        self, prompt_hash: str, agent_role: str
    ) -> tuple[str, CacheEntry] | None:
        """
        Buscar por hash exacto.

        Estrategia por backend:
          - LanceDB: filtro ``WHERE prompt_hash = ...`` (barato).
          - Store con cache persistente (RuscaDB): ``semantic_cache_get``.
          - Fallback in-memory: iteracion sobre los items de la coleccion.
        """
        native = self._persistent_cache()
        if native is not None:
            return self._search_exact_persistent(native, prompt_hash, agent_role)
        try:
            results = self._exact_search_results(prompt_hash, agent_role)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "semantic_cache: WHAT=busqueda exacta fallo; WHY=%s; "
                "WHERE=_search_exact; prompt_hash=%s",
                exc,
                prompt_hash,
            )
            return None
        for result in results:
            found = self._exact_entry_from_result(prompt_hash, agent_role, result)
            if found is not None:
                return found
        return None

    def _search_exact_persistent(
        self, store: Any, prompt_hash: str, agent_role: str
    ) -> tuple[str, CacheEntry] | None:
        """Lookup exacto contra la API de cache persistente del store.

        Args:
            store: Store que expone ``semantic_cache_get``.
            prompt_hash: Hash del prompt (clave persistente).
            agent_role: Rol del agente (informativo: la clave es el hash).

        Returns:
            ``(respuesta, entrada)`` o ``None`` si no hay valor vigente.
        """
        stored = self._read_persistent_value(store, prompt_hash)
        if stored is None:
            return None
        value, extra = stored
        if not isinstance(value, str) or not value:
            return None
        stamp = datetime.now(UTC).isoformat()
        return value, CacheEntry(
            prompt_hash=prompt_hash,
            prompt_text="",
            response=value,
            agent_role=agent_role,
            created_at=stamp,
            last_accessed=stamp,
            ttl_seconds=self._default_ttl,
            metadata=dict(extra),
        )

    def _update_hit_count(self, entry: CacheEntry) -> None:
        """Incrementar contador de hits para una entrada."""
        if self._persistent_cache() is not None and self._native_lance() is None:
            # El cache persistente (RuscaDB) no expone update parcial por clave;
            # el hit_count es telemetria, no correccion: se omite sin ruido.
            logger.debug("hit_count no soportado por el backend persistente")
            return
        try:
            self._store.update_records(
                COLLECTION_SEMANTIC_CACHE,
                filters={"prompt_hash": entry.prompt_hash},
                updates={
                    "hit_count": entry.hit_count + 1,
                    "last_accessed": datetime.now(UTC).isoformat(),
                },
            )
        except Exception as _exc:  # noqa: BLE001
            logger.warning("semantic_cache: %s", _exc)

    def _delete_entry(self, prompt_hash: str) -> None:
        """
        Eliminar una entrada del cache usando prompt_hash.

        Para LanceDB usa ``tbl.delete()`` con filtro SQL directo.
        Para el fallback in-memory remueve el item del diccionario.
        """
        persistent = self._persistent_cache()
        if persistent is not None and self._native_lance() is None:
            self._delete_persistent_entry(persistent, prompt_hash)
            return
        try:
            self._delete_backend_entry(prompt_hash)
            logger.debug("Cache entry deleted (hash=%s)", prompt_hash[:8])
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Failed to delete cache entry (hash=%s): %s",
                prompt_hash[:8], exc,
            )

    @staticmethod
    def _is_expired(created_at: str, ttl_seconds: int) -> bool:
        """Verificar si una entrada ha expirado."""
        if not created_at:
            return True
        try:
            created = datetime.fromisoformat(created_at)
            elapsed = (datetime.now(UTC) - created).total_seconds()
            return elapsed > ttl_seconds
        except (ValueError, TypeError):
            return True

    @staticmethod
    def _default_embedding(text: str) -> Any:
        """Fallback embedding: delega en ``harness.common.fallback_embedding``.

        Args:
            text: Texto a embedder.

        Returns:
            Vector numpy normalizado de dimension ``DEFAULT_EMBEDDING_DIM``.
        """
        return fallback_embedding(text, dim=DEFAULT_EMBEDDING_DIM)


    def _try_remove_pending(self, prompt_hash: str) -> bool:
        """
        Eliminar entrada existente cuyo ``response`` contenga ``[PENDING]``.

        Si existe una entrada con el ``prompt_hash`` indicado y su campo
        ``response`` incluye la subcadena ``[PENDING]``, se elimina para
        evitar duplicados cuando ``set()`` inserte la respuesta real.

        Returns:
            True si se elimino una entrada pendiente, False en caso contrario.
        """
        try:
            db = self._native_lance()
            if db is not None:
                return self._remove_pending_native(db, prompt_hash)
            return self._remove_pending_memory(prompt_hash)
        except Exception as exc:  # noqa: BLE001
            logger.warning("semantic_cache: %s", exc)
        return False
