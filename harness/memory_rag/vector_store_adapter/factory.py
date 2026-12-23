"""Factory de adaptadores para el paquete ``vector_store_adapter``.

Extraido mecanicamente de ``vector_store_adapter.py`` (regla AGR < 500
lineas). Contiene ``create_vector_store``, el factory method que
centraliza la creacion de adaptadores vectoriales.
"""
from __future__ import annotations

import logging
from typing import Any

from .base import VectorStoreAdapter
from .chroma import ChromaAdapter
from .lancedb import LanceDBAdapter
from .qdrant import QdrantAdapter

logger = logging.getLogger("harness.memory_rag.vector_store_adapter")


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

_ADAPTERS: dict[str, type] = {
    "lancedb": LanceDBAdapter,
    "chroma": ChromaAdapter,
    "qdrant": QdrantAdapter,
}


def create_vector_store(backend: str = "lancedb", **kwargs: Any) -> VectorStoreAdapter:
    """Factory method para crear instancias de adaptadores vectoriales.

    Args:
        backend: Nombre del backend ('lancedb', 'chroma', 'qdrant').
        **kwargs: Argumentos especificos del adaptador (ej: db_path, host, port).

    Returns:
        Instancia de VectorStoreAdapter configurada.

    Raises:
        ValueError: Si el backend no es soportado.
    """
    cls = _ADAPTERS.get(backend)
    if not cls:
        raise ValueError(
            f"Backend desconocido: '{backend}'. "
            f"Opciones disponibles: {list(_ADAPTERS.keys())}"
        )
    instance = cls(**kwargs)
    logger.info("VectorStoreAdapter creado: %s (backend=%s)", type(instance).__name__, backend)
    return instance
