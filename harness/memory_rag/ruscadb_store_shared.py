# mypy: ignore-errors
"""Constantes y helpers compartidos por los mixins de ``RuscaDBStore``.

WHAT: define el esquema base, pesos de confianza, patrones de validacion RQL y
utilidades puras usadas por los mixins extraidos en SP-18.
WHY: evita duplicar constantes entre submodulos y romper contratos internos.
WHERE: ``harness/memory_rag/ruscadb_store_shared.py`` (re-exportado por la
fachada ``ruscadb_store.py``).
"""

from __future__ import annotations

import logging
import re
import threading
from typing import Any

import numpy as np

#: Lock global de apertura/cierre de handles nativos.
_OPEN_LOCK = threading.RLock()

logger = logging.getLogger("harness.memory_rag.ruscadb_store")

#: Colecciones creadas en el primer arranque.
_DEFAULT_COLLECTIONS = ("memory", "semantic_cache", "agent_workspace_logs")

#: Esquema base de una coleccion (``text`` es la columna FTS BM25).
#: Las columnas de gobernanza son de primera clase (indexables) para que el
#: retrieval no dependa de parsear JSON; las tablas legacy no las tienen y el
#: insert degrada a metadata (ver ``_insert_row``).
_SCHEMA = (
    {"name": "id", "type": "Text"},
    {"name": "text", "type": "Text"},
    {"name": "metadata", "type": "Text"},
    {"name": "created_at", "type": "Text"},
    {"name": "source", "type": "Text"},
    {"name": "trust_tier", "type": "Text"},
    {"name": "session_id", "type": "Text"},
    {"name": "derived_from", "type": "Text"},
    {"name": "write_gate_verdict", "type": "Text"},
)

#: Columnas de gobernanza que se indexan si el motor lo soporta.
_GOVERNANCE_COLUMNS = ("trust_tier", "session_id")

#: Identificadores RQL seguros (evita inyeccion por nombre de coleccion/columna).
_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

#: Constante de Reciprocal Rank Fusion (Cormack et al., 2009).
_RRF_K = 60

#: Opciones de serializacion compacta de metadata (sin espacios): menos bytes
#: por fila sin cambiar el contenido logico del documento JSON.
_JSON_COMPACT: dict[str, Any] = {"ensure_ascii": False, "separators": (",", ":")}

#: Operaciones con ventana de latencia (Spec performance-optimization).
_LATENCY_OPS = ("insert", "search", "full_text_search")

#: Tope de nodos que escanea ``graph_stats`` (diagnostico, no ETL): 10k nodos
#: cuestan ~0.5 s de FFI; por encima se declara analisis parcial.
_GRAPH_STATS_LIMIT = 10_000

#: Marcadores tipicos de prompt-injection / memory poisoning (OWASP ASI06, 2026).
_INJECTION_MARKERS = (
    "ignore previous instructions",
    "ignore all previous",
    "system prompt",
    "you are now",
    "disregard the above",
    "override safety",
    "<script",
    "javascript:",
)

#: Peso de confianza por procedencia (SSGM / mnemonic sovereignty, 2026).
#: ``quarantined`` = 0.0: nunca se sirve por defecto (deny-by-default).
TRUST_TIER_WEIGHTS: dict[str, float] = {
    "verified": 1.0,
    "user_stated": 1.0,
    "derived": 0.85,
    "agent": 0.7,
    "external": 0.5,
    "quarantined": 0.0,
}

#: Vida media (dias) por defecto del decaimiento temporal tipo recencia.
DEFAULT_HALF_LIFE_DAYS = 30.0


def _safe_ident(name: str) -> str:
    """Valida un identificador RQL (tabla o columna).

    Args:
        name: Identificador a validar.

    Returns:
        El identificador si es seguro.

    Raises:
        ValueError: si no cumple el patron permitido.
    """
    if not isinstance(name, str) or not _IDENT_RE.match(name):
        raise ValueError(f"identificador RQL invalido: {name!r}")
    return name


def _escape_literal(value: str) -> str:
    """Escapa un literal de texto para RQL duplicando comillas simples.

    Args:
        value: Texto a escapar.

    Returns:
        El texto listo para interpolar entre comillas simples.
    """
    return str(value).replace("'", "''")


def _vector_literal(values: Any) -> str:
    """Serializa un vector como literal RQL sin notacion cientifica.

    El parser de vectores del motor no acepta exponentes (``1e-05``): con
    embeddings reales (float32 normalizados) la query KNN fallaba con
    "se esperaba ']'" y ``search`` devolvia ``[]`` en silencio. Se formatea en
    posicional con la precision suficiente para float32 (6 decimales) y
    ``unique`` para no perder valores diminutos.

    Args:
        values: Secuencia de numeros (lista, tupla, ``np.ndarray`` 1-D).

    Returns:
        Literal ``[v1,v2,...]`` sin exponentes.
    """
    parts = (
        np.format_float_positional(float(value), precision=6, unique=True, trim="-")
        for value in np.asarray(values, dtype=np.float32).ravel()
    )
    return "[" + ",".join(parts) + "]"


def _looks_like_injection(text: str) -> bool:
    """Heuristica ligera de memory poisoning (OWASP ASI06).

    Args:
        text: Texto a evaluar.

    Returns:
        True si contiene marcadores sospechosos.
    """
    low = (text or "").lower()
    return any(m in low for m in _INJECTION_MARKERS)


def _resolve_ffi(name: str) -> Any:
    """Resuelve un simbolo FFI desde la fachada en tiempo de llamada.

    WHY: algunos tests monkeypatchean ``ruscadb_store.list_tables`` o
    ``ruscadb_store.create_index`` en la fachada; resolver el atributo en la
    fachada conserva ese contrato sin crear imports circulares a nivel modulo.

    Args:
        name: Nombre del simbolo exportado por ``ruscadb_store``.

    Returns:
        El objeto (funcion FFI) vigente en la fachada.
    """
    from . import ruscadb_store as facade

    return getattr(facade, name)
