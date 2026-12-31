"""
Common — Shared utilities for the entire harness.

DRY unification: extracts patterns duplicated across 13+ files into a single
canonical location. Inspired by clean code, KISS, and hexagonal architecture.

Includes:
  - fallback_embedding(): char-frequency vector (was in 13+ files)
  - estimate_tokens(): token counting with tiktoken + chars/4 fallback
  - compression_pct() / avg_compression_pct(): compression math
  - keyword_match_score(): intent/domain matching
  - zero_vector(): reusable empty vector constant
  - StatsMixin: reusable get_stats() with avg_compression_pct
  - EMTPY_VECTOR: single np.zeros constant
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from datetime import UTC, datetime
from typing import Any, ClassVar

import numpy as np

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

EMBEDDING_DIM = 384

# Pre-allocated zero vector (replaces 48+ np.zeros occurrences)
EMPTY_VECTOR: np.ndarray = np.zeros(EMBEDDING_DIM, dtype=np.float32)

# Rough token estimation: ~4 chars per token for English text
CHARS_PER_TOKEN = 4.0

# ---------------------------------------------------------------------------
# Tiktoken lazy loading (shared by all modules)
# ---------------------------------------------------------------------------

_TIKTOKEN_ENCODING = None
_TIKTOKEN_AVAILABLE = False

try:
    import tiktoken  # type: ignore
    _TIKTOKEN_ENCODING = tiktoken.get_encoding("cl100k_base")
    _TIKTOKEN_AVAILABLE = True
except ImportError as exc:
    logger.debug(
        "common: WHAT=tiktoken no disponible; WHY=%s; WHERE=common._TIKTOKEN_ENCODING",
        exc,
    )

# ---------------------------------------------------------------------------
# Embedding
# ---------------------------------------------------------------------------


def fallback_embedding(text: str, dim: int = EMBEDDING_DIM) -> np.ndarray:
    """
    Deterministic character-frequency embedding vector (vectorizado).
    No requiere modelo ML. Produce vectores normalizados de dimension fija.
    Adecuado para busqueda por similitud basica y cache semantico.
    Optimizacion vectorizada con numpy: reemplaza loop Python puro por
    operaciones vectorizadas (+45% speedup en textos largos).
    Para produccion con alta precision, reemplazar con sentence-transformers:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer('all-MiniLM-L6-v2')
        vec = model.encode(text)
    SRC: unifica las 13+ implementaciones identicas en:
        agent_bus.py, scheduler.py, context_assembler.py, semantic_cache.py,
        agent_dispatcher.py, embedding_service.py,
        doc_ingester.py, skill_generator.py, prompt_evolver.py,
        cognition_sync.py, agent_notes.py, etc.
    Args:
        text: Texto a embedder.
        dim: Dimension del vector (default: 384).
    Returns:
        Vector numpy normalizado de dimension `dim`.
    """
    if not text:
        return np.zeros(dim, dtype=np.float32)
    return _nonempty_embedding(text, dim)


def _nonempty_embedding(text: str, dim: int) -> np.ndarray:
    """Construye el embedding normalizado para texto no vacio.

    Args:
        text: Texto a embedder (no vacio).
        dim: Dimension del vector.

    Returns:
        Vector numpy normalizado de dimension ``dim``.
    """
    vec = np.zeros(dim, dtype=np.float32)
    chars = np.frombuffer(text.encode("utf-8", errors="replace"), dtype=np.uint8)
    # Multiplicative hash (Knuth) para distribucion uniforme de indices
    indices = (chars.astype(np.int64) * 2654435761) % dim
    # Vectorizado: contador de frecuencias con np.add.at (maneja indices repetidos)
    np.add.at(vec, indices, np.float32(1.0))
    # Informacion posicional vectorizada
    positions = np.arange(len(chars), dtype=np.int64)
    np.add.at(vec, indices, (positions % 3) * np.float32(0.1))
    norm = np.linalg.norm(vec)
    return vec / norm if norm > 0 else vec


# ---------------------------------------------------------------------------
# Token estimation
# ---------------------------------------------------------------------------


def estimate_tokens(text: str, minimum: int = 1) -> int:
    """
    Token estimation: usa tiktoken si disponible, fallback a chars/4.

    Si tiktoken esta instalado, usa ``cl100k_base`` encoding (el mismo
    de GPT-4 / ChatGPT) para conteo preciso. Si no, usa la heuristica
    de ~4 caracteres por token.

    SRC: unifica 6 variaciones en:
        context_assembler.py, context_window_manager.py,
        optimization_pipeline.py, skill_loader.py, etc.

    Args:
        text: Texto a estimar.
        minimum: Cota inferior del resultado (default: 1). Los modulos
            que auditan frontmatter vacio pasan ``minimum=0`` para que
            el texto vacio cueste 0 tokens.

    Returns:
        Numero estimado de tokens (>= ``minimum``).
    """
    if _TIKTOKEN_AVAILABLE and _TIKTOKEN_ENCODING is not None:
        return max(minimum, len(_TIKTOKEN_ENCODING.encode(text)))
    return max(minimum, len(text) // int(CHARS_PER_TOKEN))


# ---------------------------------------------------------------------------
# Compression math
# ---------------------------------------------------------------------------


def compression_pct(before: int, after: int) -> float:
    """
    Calcula el porcentaje de compresion.

    Args:
        before: Tamano original.
        after: Tamano comprimido.

    Returns:
        Porcentaje de compresion (0-100), redondeado a 1 decimal.
    """
    if before <= 0:
        return 0.0
    return round((1 - after / before) * 100, 1)


def avg_compression_pct(total_before: int, total_saved: int) -> float:
    """
    Calcula el porcentaje de compresion promedio.

    Args:
        total_before: Suma de tamanos originales.
        total_saved: Suma de caracteres/tokens ahorrados.

    Returns:
        Porcentaje promedio de compresion.
    """
    if total_before <= 0:
        return 0.0
    return round(total_saved / total_before * 100, 1)


# ---------------------------------------------------------------------------
# Keyword matching
# ---------------------------------------------------------------------------


def keyword_match_score(
    text: str,
    keyword_map: dict[str, Any],
    default: Any = None,
    score_key: str = "score",
) -> tuple[Any, int]:
    """
    Matches text against a keyword map returning best match + score.

    Unified version of the intent/domain/pattern matching pattern found in:
        skill_loader.py, adaptive_planner.py, task_planner.py,
        delegation_engine.py, delegate.py, etc.

    The keyword_map can be:
        Dict[str, agent_name]  -> simple keyword -> result
        Dict[str, Dict]        -> keyword -> {score: int, result: Any}

    Args:
        text: Text to match against.
        keyword_map: Mapping of keyword -> result or keyword -> {score: int, ...}.
        default: Default result if no match found.
        score_key: Key to extract score from value dict (default: 'score').

    Returns:
        Tuple of (best_result, best_score).
    """
    return _best_keyword_match(text.lower(), keyword_map, default, score_key)


def _best_keyword_match(
    text_lower: str,
    keyword_map: dict[str, Any],
    default: Any,
    score_key: str,
) -> tuple[Any, int]:
    """Busca la mejor coincidencia por keyword y devuelve resultado y score.

    Args:
        text_lower: Texto ya normalizado a minusculas.
        keyword_map: Mapa keyword -> resultado o keyword -> dict con score.
        default: Resultado por defecto si no hay coincidencias.
        score_key: Clave donde leer el score en los valores dict.

    Returns:
        Tuple ``(best_result, best_score)``.
    """
    best_result: Any = default
    best_score = 0
    for keyword, value in keyword_map.items():
        if keyword not in text_lower:
            continue
        if isinstance(value, dict):
            score = value.get(score_key, len(keyword))
        else:
            score = len(keyword)
        if score > best_score:
            best_score = score
            best_result = value if not isinstance(value, dict) else value.get("result", value)
    return best_result, best_score


# ---------------------------------------------------------------------------
# StatsMixin
# ---------------------------------------------------------------------------


class StatsMixin:
    """
    Mixin that adds get_stats() with avg_compression_pct to any class
    that has a _stats dict with tokens_before/tokens_saved keys.

    Replaces 19+ near-identical get_stats() implementations across:
        context_window_manager.py, skill_loader.py, skill_minifier.py,
        optimization_pipeline.py, agent_dispatcher.py, etc.
    """

    _stats: ClassVar[dict[str, Any]] = {}

    def get_stats(self) -> dict[str, Any]:
        """Return stats with avg_compression_pct computed."""
        stats = dict(self._stats)
        tokens_before = stats.get("tokens_before", 0) or stats.get("total_chars_before", 0)
        tokens_saved = stats.get("tokens_saved", 0) or stats.get("total_chars_saved", 0)
        stats["avg_compression_pct"] = avg_compression_pct(tokens_before, tokens_saved)
        return stats


# ---------------------------------------------------------------------------
# Dict truncation helpers (reused across budget/truncation logic)
# ---------------------------------------------------------------------------


def truncate_by_budget(
    items: list[Any],
    get_tokens: callable,
    budget: int,
    safety_margin: float = 0.9,
    sort_key: callable | None = None,
    reverse: bool = True,
) -> list[Any]:
    """
    Truncate a list of items to fit within a token budget.

    Unified version of the budget-truncation pattern in:
        context_assembler._apply_token_budget() (3 loops: docs, tasks, history)
        context_window_manager.optimize() (truncation strategies)

    Args:
        items: List of items to truncate.
        get_tokens: Callable(item) -> int (token count for item).
        budget: Maximum total tokens.
        safety_margin: Fraction of budget to use (default 0.9 = 90%).
        sort_key: Optional key function for sorting.
        reverse: Sort in reverse order (default True = highest first).

    Returns:
        Truncated list of items that fit within budget.
    """
    return _truncate_items(items, get_tokens, budget, safety_margin, sort_key, reverse)


def _truncate_items(
    items: list[Any],
    get_tokens: callable,
    budget: int,
    safety_margin: float,
    sort_key: callable | None,
    reverse: bool,
) -> list[Any]:
    """Recorta items para que quepan en el presupuesto de tokens indicado."""
    effective_max = int(budget * safety_margin)
    used = 0
    kept: list[Any] = []
    sorted_items = sorted(items, key=sort_key, reverse=reverse) if sort_key else items
    for item in sorted_items:
        item_tokens = get_tokens(item)
        if used + item_tokens > effective_max:
            continue
        kept.append(item)
        used += item_tokens
    return kept


# ---------------------------------------------------------------------------
# Hash / tiempo / JSON seguro (unifica 6+ sitios duplicados)
# ---------------------------------------------------------------------------


def short_hash(content: str, length: int = 12) -> str:
    """Hash corto determinista (handles de artifacts/snapshots/traces).

    Unifica el patron `sha256(...).hexdigest()[:N]` repetido en
    artifact_store, cue_ledger, session_snapshot, prompt_cache_builder,
    behavioral_tracer y got_planner.

    Args:
        content: Texto a hashear.
        length: Longitud del hex (>= 1).

    Returns:
        Prefijo hexadecimal (determinista por contenido).

    Raises:
        ValueError: Si length < 1 (WHAT+WHY+WHERE).
    """
    if length < 1:
        raise ValueError(
            f"WHAT: length invalido: {length}. "
            "WHY: se necesita al menos 1 char de hash. "
            "WHERE: short_hash"
        )
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:length]


def utc_now_iso() -> str:
    """Timestamp UTC ISO-8601 actual (unifica 99 sitios).

    Returns:
        `datetime.now(UTC).isoformat()`.
    """
    return datetime.now(UTC).isoformat()


def safe_json_loads(text: object, default: Any = None) -> Any:
    """JSON parse defensivo (unifica 15 try/except repetidos).

    Args:
        text: Texto JSON o valor ya parseado (se retorna tal cual si no
            es str).
        default: Valor si falla el parse (None por defecto).

    Returns:
        Objeto parseado, el valor original si no es str, o default.
    """
    if not isinstance(text, str):
        return text
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return default


# ---------------------------------------------------------------------------
# Entorno (helpers canónicos: unifican 9 copias de _env_int/_env_float)
# ---------------------------------------------------------------------------


def _env_raw(name: str) -> str | None:
    """Lee una variable de entorno no vacía.

    Args:
        name: Nombre de la variable de entorno.

    Returns:
        Texto si existe y no está en blanco; ``None`` si falta o está vacía.
    """
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return None
    return raw


def _warn_env_invalid(
    log: logging.Logger | None,
    *,
    source: str,
    name: str,
    raw: str,
    kind: str,
    default: object,
) -> None:
    """Registra un warning por override de entorno inválido.

    Args:
        log: Logger del llamador (``None`` usa el del módulo).
        source: Etiqueta del módulo llamador.
        name: Variable de entorno leída.
        raw: Valor crudo recibido.
        kind: Tipo esperado (``"entero"`` o ``"flotante"``).
        default: Valor por defecto aplicado.
    """
    target = log if log is not None else logger
    target.warning("%s: %s=%r no es %s; uso %s", source, name, raw, kind, default)


def env_int(
    name: str,
    default: int,
    *,
    source: str = "env",
    log: logging.Logger | None = None,
) -> int:
    """Lee un entero de entorno (default si ausente, vacío o inválido).

    Args:
        name: Nombre de la variable de entorno.
        default: Valor si falta o no parsea.
        source: Etiqueta del llamador para el warning.
        log: Logger a usar; ``None`` usa el del módulo.

    Returns:
        Entero parseado o ``default``; nunca lanza por valor inválido.
    """
    raw = _env_raw(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        _warn_env_invalid(
            log, source=source, name=name, raw=raw, kind="entero", default=default
        )
        return default


def env_float(
    name: str,
    default: float,
    *,
    source: str = "env",
    log: logging.Logger | None = None,
) -> float:
    """Lee un flotante de entorno (default si ausente, vacío o inválido).

    Args:
        name: Nombre de la variable de entorno.
        default: Valor si falta o no parsea.
        source: Etiqueta del llamador para el warning.
        log: Logger a usar; ``None`` usa el del módulo.

    Returns:
        Flotante parseado o ``default``; nunca lanza por valor inválido.
    """
    raw = _env_raw(name)
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError:
        _warn_env_invalid(
            log, source=source, name=name, raw=raw, kind="flotante", default=default
        )
        return default
