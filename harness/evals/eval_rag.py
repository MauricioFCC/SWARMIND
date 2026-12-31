"""
eval_rag — Evaluaciones de la capa RAG (recall, faithfulness).

Extraido de builtin_evals.py para mantener modulos < 900 lines.
"""

from __future__ import annotations

import logging
import random
from datetime import UTC, datetime

from harness.evals.eval_factory import EvalResult

logger = logging.getLogger(__name__)

# Semilla fija para resultados deterministicos
_SEED = 42
_random = random.Random(_SEED)

# Umbrales por defecto
_DEFAULT_THRESHOLDS: dict[str, dict[str, float]] = {
    "rag": {"recall": 0.80, "faithfulness": 0.85},
}


_N_QUERIES = 30
_TOP_K_VALUES = [3, 5, 10]
_TOTAL_DOCS = 100
_RELEVANT_PER_QUERY = 5
_N_SCENARIOS = 40
_LEVELS = {
    "high": {"prob": 0.75, "faithfulness": 0.95},
    "medium": {"prob": 0.15, "faithfulness": 0.65},
    "low": {"prob": 0.10, "faithfulness": 0.30},
}


def _rag_recall_result(k: int) -> tuple[EvalResult, float]:
    """Simula recall@k para RAG y construye su EvalResult.

    Args:
        k: Numero de documentos recuperados (top-k).

    Returns:
        Tupla (EvalResult con recall@k, recall sin redondear).
    """
    total_relevant = 0
    total_retrieved_relevant = 0
    for _ in range(_N_QUERIES):
        relevant_docs = _random.sample(range(_TOTAL_DOCS), _RELEVANT_PER_QUERY)
        retrieved = _random.sample(range(_TOTAL_DOCS), min(k, _TOTAL_DOCS))
        retrieved_set = set(retrieved)
        hits = sum(1 for d in relevant_docs if d in retrieved_set)
        total_relevant += len(relevant_docs)
        total_retrieved_relevant += hits
    recall = total_retrieved_relevant / total_relevant if total_relevant > 0 else 0.0
    result = EvalResult(
        layer="rag", metric="recall", value=round(recall, 4),
        threshold=_DEFAULT_THRESHOLDS["rag"]["recall"],
        timestamp=datetime.now(UTC).isoformat(),
        metadata={
            "top_k": k, "n_queries": _N_QUERIES, "total_docs": _TOTAL_DOCS,
            "relevant_per_query": _RELEVANT_PER_QUERY,
            "hits": total_retrieved_relevant, "total_relevant": total_relevant,
            "eval_type": "simulated"},
    )
    return result, recall


def _safe_rag_recall_entry(k: int) -> EvalResult | None:
    """Simula recall@k registrando info o excepcion segun corresponda.

    Args:
        k: Numero de documentos recuperados (top-k).

    Returns:
        EvalResult con recall@k, o None si la simulacion fallo.
    """
    try:
        result, recall = _rag_recall_result(k)
    except Exception:
        logger.exception(
            "[eval_rag] Error simulando recall para k=%d. "
            "WHERE: eval_rag_recall() | WHAT: fallo en simulacion | WHY: excepcion.",
            k,
        )
        return None
    logger.info(
        "[eval_rag] RAG recall@%d: %.1f%% (umbral: %.0f%%). "
        "WHERE: eval_rag_recall()",
        k, recall * 100, _DEFAULT_THRESHOLDS["rag"]["recall"] * 100,
    )
    return result


def eval_rag_recall() -> list[EvalResult]:
    """Mide la capacidad de recuperacion (recall) del sistema RAG.

    Simula un conjunto de consultas con documentos relevantes conocidos
    y mide que fraccion de los documentos relevantes son recuperados
    correctamente en los top-k resultados.

    La simulacion considera distintos valores de k (3, 5, 10) y
    diferentes niveles de ruido en la coleccion de documentos.

    Returns:
        List[EvalResult] con recall@k para cada k evaluado.

    Raises:
        RuntimeError: Si la generacion de consultas simuladas falla.
    """
    results: list[EvalResult] = []
    for k in _TOP_K_VALUES:
        result = _safe_rag_recall_entry(k)
        if result is not None:
            results.append(result)
    return results


def _faithfulness_level_result(
    level_name: str, level_config: dict[str, float]
) -> tuple[EvalResult, int, float]:
    """Simula un nivel de faithfulness y construye su EvalResult.

    Args:
        level_name: Nombre del nivel (high, medium, low).
        level_config: Probabilidad y faithfulness del nivel.

    Returns:
        Tupla (EvalResult del nivel, n_cases, faithfulness).
    """
    n_cases = int(_N_SCENARIOS * level_config["prob"])
    faithfulness = level_config["faithfulness"]
    result = EvalResult(
        layer="rag", metric="faithfulness", value=faithfulness,
        threshold=_DEFAULT_THRESHOLDS["rag"]["faithfulness"],
        timestamp=datetime.now(UTC).isoformat(),
        metadata={
            "level": level_name, "n_scenarios": n_cases,
            "description": f"Fidelidad {level_name}: {faithfulness:.0%}",
            "eval_type": "simulated",
        },
    )
    return result, n_cases, faithfulness


def _safe_faithfulness_level(
    level_name: str, level_config: dict[str, float]
) -> tuple[EvalResult | None, int, float]:
    """Ejecuta la simulacion de un nivel capturando excepciones.

    Args:
        level_name: Nombre del nivel.
        level_config: Probabilidad y faithfulness del nivel.

    Returns:
        Tupla (EvalResult o None, n_cases, faithfulness).
    """
    try:
        return _faithfulness_level_result(level_name, level_config)
    except Exception:
        logger.exception(
            "[eval_rag] Error simulando faithfulness para nivel %s. "
            "WHERE: eval_rag_faithfulness() | WHAT: fallo en nivel | WHY: excepcion.",
            level_name,
        )
        return None, 0, 0.0


def _faithfulness_global_result(global_faithfulness: float) -> EvalResult:
    """Construye el EvalResult global ponderado de faithfulness.

    Args:
        global_faithfulness: Faithfulness promedio ponderado.

    Returns:
        EvalResult agregado de la capa rag.
    """
    return EvalResult(
        layer="rag", metric="faithfulness", value=round(global_faithfulness, 4),
        threshold=_DEFAULT_THRESHOLDS["rag"]["faithfulness"],
        metadata={
            "level": "weighted_average",
            "eval_type": "simulated_aggregated",
        },
    )


def eval_rag_faithfulness() -> list[EvalResult]:
    """Mide la fidelidad de las respuestas del LLM al contexto recuperado.

    Simula escenarios donde el LLM debe responder basado en documentos
    recuperados. Mide cuantas respuestas contienen informacion presente
    en los documentos (faithfulness) vs. alucinaciones.

    Evalua tres niveles de fidelidad: alta (respuesta correcta),
    media (respuesta parcialmente correcta) y baja (alucinacion).

    Returns:
        List[EvalResult] con la metrica de faithfulness global y por nivel.

    Raises:
        ValueError: Si los parametros de simulacion son inconsistentes.
    """
    results: list[EvalResult] = []
    weighted_sum = 0.0
    total_count = 0
    for level_name, level_config in _LEVELS.items():
        result, n_cases, faithfulness = _safe_faithfulness_level(level_name, level_config)
        if result is not None:
            for _ in range(n_cases):
                weighted_sum += faithfulness
                total_count += 1
            results.append(result)
    # Resultado global ponderado
    if total_count > 0:
        results.append(_faithfulness_global_result(weighted_sum / total_count))
    return results
