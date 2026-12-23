"""Helpers de schema/coleccion para ``SemanticCache`` (mixin).

Submodulo de ``ops.py`` (SP-18): extraccion mecanica de los metodos que
aseguran y recrean la coleccion ``semantic_cache`` en LanceDB o memoria.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from .constants import (
    COLLECTION_SEMANTIC_CACHE,
    DEFAULT_EMBEDDING_DIM,
    DEFAULT_TTL_SECONDS,
)

logger = logging.getLogger("harness.memory_rag.semantic_cache")


class _SemanticCacheSchemaMixin:
    """Metodos de aseguramiento/recreacion de la coleccion del cache."""

    _store: Any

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
