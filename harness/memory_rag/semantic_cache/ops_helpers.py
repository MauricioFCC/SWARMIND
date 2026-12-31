"""Helpers de consulta y borrado para ``SemanticCache`` (mixin).

Submodulo hermano de ``ops.py`` (misma API via herencia): concentra los
helpers privados de listado, busqueda exacta, borrado y retiro de entradas
pendientes para mantener ``ops.py`` por debajo de 500 lineas.
"""
from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

from harness.common import EMPTY_VECTOR

from .constants import COLLECTION_SEMANTIC_CACHE, DEFAULT_TTL_SECONDS
from .models import CacheEntry

logger = logging.getLogger("harness.memory_rag.semantic_cache")


class _SemanticCacheOpsHelpersMixin:
    """Helpers privados de listado, busqueda exacta y borrado del cache."""

    _native_lance: Callable[[], Any]
    _store: Any

    def _list_persistent_entries(self, persistent: Any) -> list[dict[str, Any]]:
        """Lista entradas del store persistente omitiendo el umbral.

        Args:
            persistent: Store con ``semantic_cache_entries``.

        Returns:
            Lista de metadatos normalizados con ``prompt_hash``.
        """
        entries = getattr(persistent, "semantic_cache_entries", None)
        if not callable(entries):
            return []
        return [
            {
                "prompt_hash": str(item.get("id") or ""),
                **(item.get("metadata") or {}),
            }
            for item in entries()
            if (item.get("metadata") or {}).get("kind") != "threshold"
        ]

    @staticmethod
    def _decode_meta(meta: Any) -> Any:
        """Decodifica metadata JSON preservando el tipo parseado.

        Args:
            meta: Metadata cruda (dict o string JSON).

        Returns:
            Valor parseado; error de JSON/TypeError da dict vacio.
        """
        if isinstance(meta, str):
            try:
                return json.loads(meta)
            except (json.JSONDecodeError, TypeError):
                return {}
        return meta

    def _list_native_entries(self) -> list[dict[str, Any]]:
        """Lista entradas desde LanceDB o el fallback en memoria.
        Returns:
            Lista de metadatos de entradas del cache.
        """
        db = self._native_lance()
        if db is not None:
            rows = (
                db.open_table(COLLECTION_SEMANTIC_CACHE)
                .search()
                .limit(100000)
                .to_list()
            )
            out: list[dict[str, Any]] = []
            for row in rows:
                raw_meta = row.get("metadata")
                meta = (
                    self._decode_meta(raw_meta)
                    if isinstance(raw_meta, str)
                    else raw_meta
                )
                if isinstance(meta, dict):
                    out.append(meta)
            return out
        col = getattr(self._store, "_mem_collections", {}).get(
            COLLECTION_SEMANTIC_CACHE
        )
        if col:
            return [dict(item.metadata) for item in col.items.values()]
        return []

    def _exact_search_results(
        self, prompt_hash: str, agent_role: str
    ) -> list[dict[str, Any]]:
        """Obtiene filas candidatas para el hash en LanceDB o memoria.

        Args:
            prompt_hash: Hash exacto del prompt.
            agent_role: Rol solicitado (``'*'`` coincide con cualquiera).

        Returns:
            Lista de filas candidatas con metadata y score.
        """
        db = self._native_lance()
        if db is not None:
            tbl = db.open_table(COLLECTION_SEMANTIC_CACHE)
            where_clause = f"prompt_hash = '{prompt_hash}'"
            if agent_role != "*":
                where_clause += f" AND agent_role = '{agent_role}'"
            result: list[dict[str, Any]] = (
                tbl.search(EMPTY_VECTOR.tolist())
                .where(where_clause)
                .limit(1)
                .to_list()
            )
            return result
        return self._mem_exact_results(prompt_hash, agent_role)

    def _mem_exact_results(
        self, prompt_hash: str, agent_role: str
    ) -> list[dict[str, Any]]:
        """Busca coincidencias exactas en el fallback en memoria.
        Args:
            prompt_hash: Hash exacto del prompt.
            agent_role: Rol solicitado (``'*'`` coincide con cualquiera).

        Returns:
            Lista de filas candidatas con metadata y score.
        """
        col = getattr(self._store, "_mem_collections", {}).get(
            COLLECTION_SEMANTIC_CACHE
        )
        results: list[dict[str, Any]] = []
        if col:
            for item in col.items.values():
                meta = item.metadata
                if meta.get("prompt_hash") != prompt_hash:
                    continue
                r_role = meta.get("agent_role", "*")
                if agent_role != "*" and r_role not in (agent_role, "*"):
                    continue
                results.append({
                    "metadata": meta,
                    "score": 1.0,
                    "created_at": item.created_at,
                })
                break
        return results

    def _exact_entry_from_result(
        self, prompt_hash: str, agent_role: str, result: dict[str, Any]
    ) -> tuple[str, CacheEntry] | None:
        """Convierte una fila cruda en ``CacheEntry`` si es valida.

        Args:
            prompt_hash: Hash exacto del prompt.
            agent_role: Rol solicitado (``'*'`` coincide con cualquiera).
            result: Fila con ``metadata`` y campos opcionales.

        Returns:
            ``(respuesta, entrada)`` o ``None`` si la fila no sirve.
        """
        meta = result.get("metadata", {})
        if isinstance(meta, str):
            meta = self._decode_meta(meta)
        if not isinstance(meta, dict):
            return None
        result_role = meta.get("agent_role", "*")
        if agent_role != "*" and result_role not in (agent_role, "*"):
            return None
        response = meta.get("response", "") or result.get("response", "")
        if not response:
            return None
        return response, self._exact_entry(prompt_hash, meta, response, result)

    @staticmethod
    def _exact_entry(
        prompt_hash: str, meta: dict[str, Any],
        response: str, result: dict[str, Any],
    ) -> CacheEntry:
        """Construye la ``CacheEntry`` a partir de metadata y fila cruda.

        Args:
            prompt_hash: Hash exacto del prompt.
            meta: Metadata ya decodificada de la fila.
            response: Respuesta encontrada en la fila.
            result: Fila cruda de respaldo para campos ausentes.

        Returns:
            Entrada de cache reconstruida.
        """
        result_role = meta.get("agent_role", "*")
        return CacheEntry(
            prompt_hash=prompt_hash,
            prompt_text=meta.get("prompt_text", "") or result.get("prompt_text", ""),
            response=response,
            agent_role=result_role,
            created_at=meta.get("created_at", "") or result.get("created_at", ""),
            last_accessed=meta.get("last_accessed", "")
            or result.get("last_accessed", ""),
            ttl_seconds=meta.get("ttl_seconds", DEFAULT_TTL_SECONDS)
            or result.get("ttl_seconds", DEFAULT_TTL_SECONDS),
            hit_count=meta.get("hit_count", 1) or result.get("hit_count", 1),
        )

    @staticmethod
    def _read_persistent_value(
        store: Any, prompt_hash: str
    ) -> tuple[Any, dict[str, Any]] | None:
        """Lee valor y metadata extra del cache persistente del store.

        Args:
            store: Store con ``semantic_cache_get`` o ``_meta``.
            prompt_hash: Clave del prompt.

        Returns:
            ``(valor, metadata_extra)`` o ``None`` si fallo o no existe.
        """
        try:
            getter = getattr(store, "semantic_cache_get_meta", None)
            if callable(getter):
                stored = getter(prompt_hash)
                if stored is None:
                    return None
                value, extra = stored
                return value, extra
            return store.semantic_cache_get(prompt_hash), {}
        except Exception as exc:  # noqa: BLE001
            logger.debug("semantic_cache_get fallo: %s", exc)
            return None

    @staticmethod
    def _delete_persistent_entry(persistent: Any, prompt_hash: str) -> None:
        """Borra una entrada del cache persistente si el store lo soporta.

        Args:
            persistent: Store con ``semantic_cache_delete`` opcional.
            prompt_hash: Clave a eliminar.
        """
        deleter = getattr(persistent, "semantic_cache_delete", None)
        if callable(deleter):
            deleter(prompt_hash)
        logger.debug("Cache entry deleted (persistent, hash=%s)", prompt_hash[:8])

    def _delete_backend_entry(self, prompt_hash: str) -> None:
        """Borra la entrada en LanceDB o en el fallback en memoria.

        Args:
            prompt_hash: Clave de la entrada a borrar.
        """
        db = self._native_lance()
        if db is not None:
            tbl = db.open_table(COLLECTION_SEMANTIC_CACHE)
            tbl.delete(f"prompt_hash = '{prompt_hash}'")
            return
        col = getattr(self._store, "_mem_collections", {}).get(
            COLLECTION_SEMANTIC_CACHE
        )
        if col:
            to_del = [
                key
                for key, item in col.items.items()
                if item.metadata.get("prompt_hash") == prompt_hash
            ]
            for key in to_del:
                del col.items[key]

    @staticmethod
    def _remove_pending_native(db: Any, prompt_hash: str) -> bool:
        """Elimina la entrada pendiente en LanceDB si existe.

        Args:
            db: Conexion LanceDB.
            prompt_hash: Hash del prompt a buscar.

        Returns:
            True si se borro una entrada ``[PENDING]``.
        """
        tbl = db.open_table(COLLECTION_SEMANTIC_CACHE)
        results = (
            tbl.search(EMPTY_VECTOR.tolist())
            .where(f"prompt_hash = '{prompt_hash}'")
            .limit(1)
            .to_list()
        )
        if results and "[PENDING]" in results[0].get("response", ""):
            tbl.delete(f"prompt_hash = '{prompt_hash}'")
            return True
        return False

    def _remove_pending_memory(self, prompt_hash: str) -> bool:
        """Elimina la entrada pendiente del fallback en memoria.

        Args:
            prompt_hash: Hash del prompt a buscar.

        Returns:
            True si se borro una entrada ``[PENDING]``.
        """
        col = getattr(self._store, "_mem_collections", {}).get(
            COLLECTION_SEMANTIC_CACHE
        )
        if col:
            for key, item in list(col.items.items()):
                meta = item.metadata
                if (
                    meta.get("prompt_hash") == prompt_hash
                    and "[PENDING]" in meta.get("response", "")
                ):
                    del col.items[key]
                    return True
        return False
