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
        """Asegura que la coleccion ``semantic_cache`` exista con schema correcto.

        Reutiliza la coleccion si el schema es completo; si falta o esta
        incompleto la crea/recrea (LanceDB o fallback in-memory).
        """
        try:
            if self._has_lancedb():
                self._ensure_lancedb_collection()
            else:
                self._ensure_memory_collection()
        except Exception as exc:  # noqa: BLE001
            self._recover_ensure_failure(exc)

    def _has_lancedb(self) -> bool:
        """True si el store tiene LanceDB disponible y conectado.

        Returns:
            True si ``_lancedb_available`` y ``_db`` estan activos.
        """
        available = getattr(self._store, "_lancedb_available", False)
        return bool(available and getattr(self._store, "_db", None) is not None)

    def _ensure_lancedb_collection(self) -> None:
        """Verifica o crea la tabla LanceDB con el schema de semantic_cache."""
        db = self._store._db
        if COLLECTION_SEMANTIC_CACHE in set(db.list_tables().tables):
            tbl = db.open_table(COLLECTION_SEMANTIC_CACHE)
            fields = {f.name for f in tbl.schema}
            if "prompt_hash" in fields and "response" in fields:
                logger.debug(
                    "Collection '%s' exists with correct schema, reusing",
                    COLLECTION_SEMANTIC_CACHE,
                )
                return
            logger.warning(
                "Collection '%s' has incomplete schema, recreating",
                COLLECTION_SEMANTIC_CACHE,
            )
            db.drop_table(COLLECTION_SEMANTIC_CACHE)
        self._create_collection_with_schema()

    def _ensure_memory_collection(self) -> None:
        """Crea la coleccion in-memory si aun no existe."""
        if COLLECTION_SEMANTIC_CACHE not in self._store.list_collections():
            self._create_collection_with_schema()
        else:
            logger.debug(
                "Collection '%s' already exists (in-memory), reusing",
                COLLECTION_SEMANTIC_CACHE,
            )

    def _recover_ensure_failure(self, exc: Exception) -> None:
        """Ultimo recurso ante fallo: intenta recrear con overwrite.

        Args:
            exc: Excepcion original que provoco el fallo.
        """
        try:
            logger.warning(
                "Ensuring collection '%s' failed (%s), trying overwrite",
                COLLECTION_SEMANTIC_CACHE,
                exc,
            )
            self._recreate_collection_with_schema()
        except Exception as inner:  # noqa: BLE001
            logger.warning(
                "Could not ensure collection '%s': %s",
                COLLECTION_SEMANTIC_CACHE,
                inner,
            )

    def _create_collection_with_schema(self) -> None:
        """Crea la coleccion con un sample row para definir el schema.

        LanceVectorStore.create_collection() usa data=[] que falla en
        LanceDB 0.33+; se crea la tabla con un sample row y se borra.
        """
        if self._has_lancedb():
            self._write_lancedb_schema("create")
            logger.info(
                "Created LanceDB table '%s' with semantic_cache schema",
                COLLECTION_SEMANTIC_CACHE,
            )
        else:
            self._store.create_collection(COLLECTION_SEMANTIC_CACHE)
            logger.info("Created collection '%s' (in-memory)", COLLECTION_SEMANTIC_CACHE)

    @staticmethod
    def _schema_sample() -> dict[str, Any]:
        """Construye el sample row que define el schema semantic_cache.

        Returns:
            Dict con todas las columnas del schema y valores placeholder.
        """
        now = datetime.now(UTC).isoformat()
        return {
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

    def _write_lancedb_schema(self, mode: str) -> None:
        """Crea la tabla LanceDB con sample row y borra el placeholder.

        Args:
            mode: Modo de creacion de LanceDB (``create`` u ``overwrite``).
        """
        db = self._store._db
        db.create_table(
            COLLECTION_SEMANTIC_CACHE,
            data=[self._schema_sample()],
            mode=mode,
        )
        db.open_table(COLLECTION_SEMANTIC_CACHE).delete("id = '__schema_init__'")

    def _recreate_collection_with_schema(self) -> None:
        """Forzar recreacion de la coleccion con schema completo (overwrite)."""
        if self._has_lancedb():
            self._write_lancedb_schema("overwrite")
            logger.info(
                "Recreated LanceDB table '%s' with semantic_cache schema (overwrite)",
                COLLECTION_SEMANTIC_CACHE,
            )
            return
        mem = getattr(self._store, "_mem_collections", {})
        if COLLECTION_SEMANTIC_CACHE in mem:
            del mem[COLLECTION_SEMANTIC_CACHE]
        self._store.create_collection(COLLECTION_SEMANTIC_CACHE)
        logger.info("Recreated collection '%s' (in-memory overwrite)", COLLECTION_SEMANTIC_CACHE)
