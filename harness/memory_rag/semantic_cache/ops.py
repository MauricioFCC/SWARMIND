"""Helpers internos de ``SemanticCache`` (mixin).

Extraido mecanicamente de ``semantic_cache.py`` (regla AGR < 500 lineas).
Contiene los metodos privados de ``SemanticCache`` como mixin para que la
clase en ``core.py`` conserve la misma API sin cambios de logica ni firmas.
"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import UTC, datetime
from typing import Any

from harness.common import EMPTY_VECTOR, fallback_embedding

from .constants import (
    COLLECTION_SEMANTIC_CACHE,
    DEFAULT_EMBEDDING_DIM,
    DEFAULT_TTL_SECONDS,
)
from .models import CacheEntry

logger = logging.getLogger("harness.memory_rag.semantic_cache")


class _SemanticCacheOpsMixin:
    """Metodos privados de ``SemanticCache`` (backend y utilidades)."""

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
            Lista de dicts de metadata; las entradas persistentes exponen su
            clave como ``prompt_hash``.
        """
        persistent = self._persistent_cache()
        if persistent is not None and self._native_lance() is None:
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
        try:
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
                    meta = row.get("metadata")
                    if isinstance(meta, str):
                        try:
                            meta = json.loads(meta)
                        except (json.JSONDecodeError, TypeError):
                            meta = {}
                    if isinstance(meta, dict):
                        out.append(meta)
                return out
            col = getattr(self._store, "_mem_collections", {}).get(
                COLLECTION_SEMANTIC_CACHE
            )
            if col:
                return [dict(item.metadata) for item in col.items.values()]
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
            db = self._native_lance()
            if db is not None:
                tbl = db.open_table(COLLECTION_SEMANTIC_CACHE)
                # Construir WHERE con prompt_hash (+ agent_role si aplica)
                where_clause = f"prompt_hash = '{prompt_hash}'"
                if agent_role != "*":
                    where_clause += f" AND agent_role = '{agent_role}'"
                results = (
                    tbl.search(EMPTY_VECTOR.tolist())
                    .where(where_clause)
                    .limit(1)
                    .to_list()
                )
            else:
                # Fallback in-memory
                col = getattr(self._store, "_mem_collections", {}).get(
                    COLLECTION_SEMANTIC_CACHE
                )
                results = []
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
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "semantic_cache: WHAT=busqueda exacta fallo; WHY=%s; "
                "WHERE=_search_exact; prompt_hash=%s",
                exc,
                prompt_hash,
            )
            return None

        for result in results:
            meta = result.get("metadata", {})
            # LanceDB almacena metadata como JSON string; convertirlo
            if isinstance(meta, str):
                try:
                    meta = json.loads(meta)
                except (json.JSONDecodeError, TypeError):
                    meta = {}
            if not isinstance(meta, dict):
                continue
            # Verificar agent_role (por si no se pudo incluir en WHERE)
            result_role = meta.get("agent_role", "*")
            if agent_role != "*" and result_role not in (agent_role, "*"):
                continue
            response = meta.get("response", "") or result.get("response", "")
            if not response:
                continue
            entry = CacheEntry(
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
            return response, entry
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
        try:
            getter = getattr(store, "semantic_cache_get_meta", None)
            if callable(getter):
                stored = getter(prompt_hash)
                if stored is None:
                    return None
                value, extra = stored
            else:
                value = store.semantic_cache_get(prompt_hash)
                extra = {}
        except Exception as exc:  # noqa: BLE001
            logger.debug("semantic_cache_get fallo: %s", exc)
            return None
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
            deleter = getattr(persistent, "semantic_cache_delete", None)
            if callable(deleter):
                deleter(prompt_hash)
            logger.debug("Cache entry deleted (persistent, hash=%s)", prompt_hash[:8])
            return
        try:
            db = self._native_lance()
            if db is not None:
                tbl = db.open_table(COLLECTION_SEMANTIC_CACHE)
                tbl.delete(f"prompt_hash = '{prompt_hash}'")
            else:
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

    def _ensure_collection(self) -> None:
        """
        Asegurar que la coleccion ``semantic_cache`` existe con el schema correcto.

        Si la coleccion ya existe y tiene las columnas requeridas (``prompt_hash``,
        ``response``, etc.), la reutiliza. Si existe pero con schema incompleto
        (ej: creada por ``_ensure_lancedb_collections`` sin campos personalizados),
        la elimina y la recrea. Solo crea si no existe (no destructivo cuando el
        schema es correcto).
        """
        try:
            lancedb_available = getattr(self._store, '_lancedb_available', False)
            lancedb_db = getattr(self._store, '_db', None)

            if lancedb_available and lancedb_db is not None:
                # Usar list_tables() (no-deprecated) en lugar de table_names()
                tbl_names = set(lancedb_db.list_tables().tables)
                if COLLECTION_SEMANTIC_CACHE in tbl_names:
                    tbl = lancedb_db.open_table(COLLECTION_SEMANTIC_CACHE)
                    field_names = {f.name for f in tbl.schema}
                    # Verificar que tenga las columnas personalizadas
                    if "prompt_hash" in field_names and "response" in field_names:
                        logger.debug(
                            "Collection '%s' exists with correct schema, reusing",
                            COLLECTION_SEMANTIC_CACHE,
                        )
                        return
                    # Schema incompleto -> eliminar y recrear
                    logger.warning(
                        "Collection '%s' has incomplete schema, recreating",
                        COLLECTION_SEMANTIC_CACHE,
                    )
                    lancedb_db.drop_table(COLLECTION_SEMANTIC_CACHE)
                self._create_collection_with_schema()
            else:
                # Fallback in-memory: usar list_collections()
                existing = self._store.list_collections()
                if COLLECTION_SEMANTIC_CACHE not in existing:
                    self._create_collection_with_schema()
                else:
                    logger.debug(
                        "Collection '%s' already exists (in-memory), reusing",
                        COLLECTION_SEMANTIC_CACHE,
                    )
        except Exception as exc:  # noqa: BLE001
            # Ultimo recurso: intentar crear con overwrite
            try:
                logger.warning(
                    "Ensuring collection '%s' failed (%s), trying overwrite",
                    COLLECTION_SEMANTIC_CACHE, exc,
                )
                self._recreate_collection_with_schema()
            except Exception as inner:  # noqa: BLE001
                logger.warning(
                    "Could not ensure collection '%s': %s",
                    COLLECTION_SEMANTIC_CACHE, inner,
                )

    def _create_collection_with_schema(self) -> None:
        """Crear la coleccion con un sample row para definir el schema.

        LanceVectorStore.create_collection() usa data=[] que falla en
        LanceDB 0.33+. En su lugar, creamos la tabla directamente con
        un sample row que define todas las columnas necesarias, y luego
        borramos el placeholder.
        """
        lancedb_available = getattr(self._store, '_lancedb_available', False)
        lancedb_db = getattr(self._store, '_db', None)

        if lancedb_available and lancedb_db is not None:
            now = datetime.now(UTC).isoformat()
            sample = {
                "id": "__schema_init__",
                "vector": [0.0] * DEFAULT_EMBEDDING_DIM,
                "metadata": "{}",
                "created_at": now,
                "prompt_hash": "",
                "prompt_text": "",
                "prompt_text_short": "",
                "response": "",
                "agent_role": "",
                "hit_count": 0,
                "last_accessed": now,
                "ttl_seconds": DEFAULT_TTL_SECONDS,
            }
            lancedb_db.create_table(
                COLLECTION_SEMANTIC_CACHE,
                data=[sample],
                mode="create",
            )
            tbl = lancedb_db.open_table(COLLECTION_SEMANTIC_CACHE)
            tbl.delete("id = '__schema_init__'")
            logger.info(
                "Created LanceDB table '%s' with semantic_cache schema",
                COLLECTION_SEMANTIC_CACHE,
            )
        else:
            # Fallback: create_collection funciona para in-memory
            self._store.create_collection(COLLECTION_SEMANTIC_CACHE)
            logger.info("Created collection '%s' (in-memory)", COLLECTION_SEMANTIC_CACHE)

    def _recreate_collection_with_schema(self) -> None:
        """Forzar recreacion de la coleccion con schema completo (overwrite)."""
        lancedb_available = getattr(self._store, '_lancedb_available', False)
        lancedb_db = getattr(self._store, '_db', None)

        if lancedb_available and lancedb_db is not None:
            now = datetime.now(UTC).isoformat()
            sample = {
                "id": "__schema_init__",
                "vector": [0.0] * DEFAULT_EMBEDDING_DIM,
                "metadata": "{}",
                "created_at": now,
                "prompt_hash": "",
                "prompt_text": "",
                "prompt_text_short": "",
                "response": "",
                "agent_role": "",
                "hit_count": 0,
                "last_accessed": now,
                "ttl_seconds": DEFAULT_TTL_SECONDS,
            }
            lancedb_db.create_table(
                COLLECTION_SEMANTIC_CACHE,
                data=[sample],
                mode="overwrite",
            )
            tbl = lancedb_db.open_table(COLLECTION_SEMANTIC_CACHE)
            tbl.delete("id = '__schema_init__'")
            logger.info(
                "Recreated LanceDB table '%s' with semantic_cache schema (overwrite)",
                COLLECTION_SEMANTIC_CACHE,
            )
        else:
            # Fallback in-memory: recrear
            mem = getattr(self._store, "_mem_collections", {})
            if COLLECTION_SEMANTIC_CACHE in mem:
                del mem[COLLECTION_SEMANTIC_CACHE]
            self._store.create_collection(COLLECTION_SEMANTIC_CACHE)
            logger.info("Recreated collection '%s' (in-memory overwrite)", COLLECTION_SEMANTIC_CACHE)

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
            else:
                col = getattr(self._store, "_mem_collections", {}).get(
                    COLLECTION_SEMANTIC_CACHE
                )
                if col:
                    for key, item in list(col.items.items()):
                        if item.metadata.get("prompt_hash") == prompt_hash and "[PENDING]" in item.metadata.get("response", ""):
                                del col.items[key]
                                return True
        except Exception as _exc:  # noqa: BLE001
            logger.warning("semantic_cache: %s", _exc)
        return False
