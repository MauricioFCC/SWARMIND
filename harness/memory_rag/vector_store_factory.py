"""Factory de vector stores: punto unico de construccion (ports & adapters).

La capa de aplicacion pide un ``VectorStorePort`` sin conocer la
infraestructura. **RuscaDB es el unico backend persistente** (ciclo 11.102:
LanceDB sale de la ecuacion); ``memory`` queda solo como doble efimero para
tests hermeticos (sin motor ni DLL).

Referencia: Clean Architecture (Martin 2017), Hexagonal (Cockburn),
ADR-0098 (puertos de dominio), ADR-0111 (RuscaDB unico backend).
"""

from __future__ import annotations

import logging
import os
from typing import Any, cast

from harness.domain.ports import VectorStorePort

from .lance_vector_store import LanceVectorStore
from .ruscadb_store import RuscaDBStore

logger = logging.getLogger("harness.memory_rag.vector_store_factory")

#: Backends soportados: RuscaDB (persistente) e in-memory (solo tests).
SUPPORTED_BACKENDS = ("ruscadb", "memory")

#: Backend por defecto: RuscaDB es la persistencia unica (ciclo 11.42).
DEFAULT_BACKEND = "ruscadb"

#: Backends retirados: se falla cerrado con instruccion de migracion.
RETIRED_BACKENDS = {
    "lancedb": (
        "LanceDB se retiro como backend de memoria (ADR-0111); "
        "migra con `python scripts/migrate_lance_to_rusca.py`"
    ),
    "lance": "nombre antiguo de LanceDB; usa RuscaDB (ADR-0111)",
}


def _resolve_backend(backend: str | None, config: Any) -> str:
    """Resuelve el backend con precedencia argumento > env > config > default.

    Args:
        backend: Backend explicito (opcional).
        config: Objeto de configuracion con ``backend``/``vector_backend``.

    Returns:
        Nombre del backend normalizado en minusculas.
    """
    if backend is None:
        backend = os.environ.get("VECTOR_BACKEND")
    if backend is None and config is not None:
        candidate = getattr(config, "vector_backend", None)
        if candidate is None:
            candidate = getattr(config, "backend", None)
        backend = getattr(candidate, "value", candidate)
    return str(backend or DEFAULT_BACKEND).lower()


def get_vector_store(
    backend: str | None = None,
    db_path: str | None = None,
    allow_fallback: bool = False,
    config: Any = None,
) -> VectorStorePort:
    """Devuelve un adaptador de memoria que cumple ``VectorStorePort``.

    Precedencia: argumento > env ``VECTOR_BACKEND`` > config > ``ruscadb``.

    Args:
        backend: Backend pedido (``ruscadb`` o ``memory``).
        db_path: Ruta de la base; None usa el default del adaptador.
        allow_fallback: Permite degradar a in-memory.
        config: MemoryConfig opcional.

    Returns:
        Adaptador que implementa ``VectorStorePort``.

    Raises:
        ValueError: Si el backend no esta soportado o esta retirado.
        TypeError: Si el adaptador construido no cumple el puerto.
    """
    resolved = _resolve_backend(backend, config)
    _validate_backend_name(resolved)
    store = _build_store(resolved, db_path, allow_fallback, config)
    _assert_store_port(store, resolved)
    logger.debug("vector store listo: backend=%s tipo=%s", resolved, type(store).__name__)
    return cast(VectorStorePort, store)


def _validate_backend_name(resolved: str) -> None:
    """Valida que el backend resuelto no este retirado y sea soportado.

    Args:
        resolved: Nombre normalizado del backend.

    Raises:
        ValueError: Si esta retirado o no esta en ``SUPPORTED_BACKENDS``.
    """
    if resolved in RETIRED_BACKENDS:
        raise ValueError(
            "get_vector_store | WHAT=backend_retirado | "
            f"WHY={RETIRED_BACKENDS[resolved]} | WHERE=vector_store_factory | "
            f"backend={resolved!r}"
        )
    if resolved not in SUPPORTED_BACKENDS:
        raise ValueError(
            "get_vector_store | WHAT=backend_invalido | "
            f"WHY=no_soportado | WHERE=vector_store_factory | "
            f"backend={resolved!r} | soportados={SUPPORTED_BACKENDS}"
        )


def _build_store(
    resolved: str,
    db_path: str | None,
    allow_fallback: bool,
    config: Any,
) -> Any:
    """Construye el adaptador concreto correspondiente al backend.

    Args:
        resolved: Backend validado.
        db_path: Ruta de la base o None.
        allow_fallback: Permite degradar a in-memory.
        config: MemoryConfig opcional.

    Returns:
        Instancia concreta del store (aun sin validar el puerto).
    """
    if resolved == "ruscadb":
        return RuscaDBStore(
            db_path=db_path, allow_fallback=allow_fallback, config=config
        )
    return LanceVectorStore(
        db_path=db_path, allow_fallback=True, config=config, backend="memory"
    )


def _assert_store_port(store: Any, resolved: str) -> None:
    """Verifica que el adaptador construido cumpla ``VectorStorePort``.

    Args:
        store: Adaptador recien construido.
        resolved: Backend validado (para el mensaje).

    Raises:
        TypeError: Si el adaptador no implementa el puerto.
    """
    if not isinstance(store, VectorStorePort):
        raise TypeError(
            "get_vector_store | WHAT=contrato_incumplido | "
            f"WHY=no_implementa_VectorStorePort | WHERE=vector_store_factory | "
            f"tipo={type(store).__name__} | backend={resolved}"
        )


__all__ = ["DEFAULT_BACKEND", "SUPPORTED_BACKENDS", "get_vector_store"]
