"""
eval_llm — Evaluaciones de la capa LLM (accuracy, latency, cost).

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
    "llm": {"accuracy": 0.85, "latency": 2.0, "cost": 0.005},
}


_N_QUESTIONS = 50
_MODEL_VARIANTS = [
    {"model": "gpt-4o", "prompt": "estandar", "base_acc": 0.92},
    {"model": "gpt-4o-mini", "prompt": "estandar", "base_acc": 0.88},
    {"model": "gpt-4o", "prompt": "few-shot", "base_acc": 0.95},
]
_N_SAMPLES = 100
_MODEL_LATENCY_PARAMS = {
    "gpt-4o": {"mean": 1.2, "std": 0.4},
    "gpt-4o-mini": {"mean": 0.6, "std": 0.2},
    "claude-3-opus": {"mean": 1.8, "std": 0.6},
}
_PRICING_PER_MODEL = {
    "gpt-4o": {"input": 2.50e-6, "output": 10.00e-6},
    "gpt-4o-mini": {"input": 0.15e-6, "output": 0.60e-6},
    "claude-3-opus": {"input": 15.00e-6, "output": 75.00e-6},
}
_AVG_INPUT_TOKENS = 500
_AVG_OUTPUT_TOKENS = 200


def _accuracy_variant(variant: dict[str, object], n_questions: int) -> tuple[EvalResult, int]:
    """Simula una variante de accuracy y construye su EvalResult.

    Args:
        variant: Variante con model, prompt y base_acc.
        n_questions: Numero de preguntas simuladas.

    Returns:
        Tupla (EvalResult de la variante, correct).
    """
    correct = sum(1 for _ in range(n_questions) if _random.random() < float(variant["base_acc"]))
    accuracy = correct / n_questions
    result = EvalResult(
        layer="llm", metric="accuracy", value=round(accuracy, 4),
        threshold=_DEFAULT_THRESHOLDS["llm"]["accuracy"],
        timestamp=datetime.now(UTC).isoformat(),
        metadata={
            "model": variant["model"], "prompt_type": variant["prompt"],
            "n_questions": n_questions, "n_correct": correct,
            "eval_type": "simulated",
        },
    )
    logger.info(
        "[eval_llm] LLM accuracy %s/%s: %.1f%% (umbral: %.0f%%). "
        "WHERE: eval_llm_accuracy()",
        variant["model"], variant["prompt"], accuracy * 100,
        _DEFAULT_THRESHOLDS["llm"]["accuracy"] * 100,
    )
    return result, correct


def _safe_accuracy_variant(
    variant: dict[str, object], n_questions: int
) -> tuple[EvalResult | None, int]:
    """Ejecuta la simulacion de una variante capturando excepciones.

    Args:
        variant: Variante con model, prompt y base_acc.
        n_questions: Numero de preguntas simuladas.

    Returns:
        Tupla (EvalResult o None, correct).
    """
    try:
        return _accuracy_variant(variant, n_questions)
    except Exception:
        logger.exception(
            "[eval_llm] Error simulando accuracy para variante %s. "
            "WHERE: eval_llm_accuracy() | WHAT: fallo en variante de modelo | WHY: excepcion.",
            variant.get("model", "?"),
        )
        return None, 0


def _accuracy_global_result(total_correct: int, total_questions: int) -> EvalResult:
    """Construye el EvalResult global agregado de accuracy.

    Args:
        total_correct: Respuestas correctas acumuladas.
        total_questions: Preguntas simuladas acumuladas.

    Returns:
        EvalResult agregado con la accuracy global.
    """
    global_acc = total_correct / total_questions
    return EvalResult(
        layer="llm", metric="accuracy", value=round(global_acc, 4),
        threshold=_DEFAULT_THRESHOLDS["llm"]["accuracy"],
        metadata={
            "model": "all", "n_questions": total_questions,
            "n_correct": total_correct, "eval_type": "simulated_aggregated",
        },
    )


def eval_llm_accuracy() -> list[EvalResult]:
    """Evalua la exactitud (accuracy) del LLM en respuestas simuladas.

    Simula un conjunto de N preguntas con respuestas esperadas y mide
    cuantas respuestas generadas son correctas. Usa un generador
    deterministico basado en semilla fija.

    La simulacion considera diferentes variantes de prompt y modelos
    para producir una distribucion realista de aciertos.

    Returns:
        List[EvalResult] con un resultado de accuracy global y uno por
        variante de prompt si hay diferencias significativas.

    Raises:
        RuntimeError: Si el generador aleatorio falla al producir valores.
    """
    results: list[EvalResult] = []
    total_correct = 0
    total_questions = 0
    for variant in _MODEL_VARIANTS:
        result, correct = _safe_accuracy_variant(variant, _N_QUESTIONS)
        if result is None:
            continue
        results.append(result)
        total_correct += correct
        total_questions += _N_QUESTIONS
    if total_questions > 0:
        results.append(_accuracy_global_result(total_correct, total_questions))
    return results


def _latency_percentiles(
    params: dict[str, float], n_samples: int
) -> tuple[float, float, float]:
    """Genera muestras log-normales y calcula sus percentiles P50/P95/P99.

    Args:
        params: Media y desviacion de la distribucion log-normal.
        n_samples: Numero de muestras a generar.

    Returns:
        Tupla (p50, p95, p99) en segundos.
    """
    samples = [
        round(_random.lognormvariate(params["mean"], params["std"]), 4)
        for _ in range(n_samples)
    ]
    samples.sort()
    p50 = samples[int(len(samples) * 0.50)]
    p95 = samples[int(len(samples) * 0.95)]
    p99 = samples[int(len(samples) * 0.99)]
    return p50, p95, p99


def _latency_percentile_result(
    model_name: str, percentile_name: str, value: float, n_samples: int
) -> EvalResult:
    """Construye el EvalResult de un percentil de latencia LLM.

    Args:
        model_name: Nombre del modelo.
        percentile_name: Etiqueta del percentil (P50, P95, P99).
        value: Latencia medida en segundos.
        n_samples: Numero de muestras generadas.

    Returns:
        EvalResult de latencia para el percentil.
    """
    return EvalResult(
        layer="llm", metric=f"latency_{percentile_name.lower()}",
        value=value, threshold=_DEFAULT_THRESHOLDS["llm"]["latency"],
        timestamp=datetime.now(UTC).isoformat(),
        metadata={
            "model": model_name, "percentile": percentile_name,
            "n_samples": n_samples, "unit": "seconds",
            "eval_type": "simulated",
        },
    )


def _latency_model_results(
    model_name: str, params: dict[str, float], n_samples: int
) -> list[EvalResult]:
    """Simula latencias de un modelo y construye sus resultados P50/P95/P99.

    Args:
        model_name: Nombre del modelo simulado.
        params: Media y desviacion de la distribucion log-normal.
        n_samples: Numero de muestras a generar.

    Returns:
        Lista de tres EvalResult (P50, P95, P99).
    """
    p50, p95, p99 = _latency_percentiles(params, n_samples)
    results: list[EvalResult] = []
    for percentile_name, value in [("P50", p50), ("P95", p95), ("P99", p99)]:
        results.append(_latency_percentile_result(
            model_name, percentile_name, value, n_samples))
    logger.info(
        "[eval_llm] LLM latency %s: P50=%.2fs P95=%.2fs P99=%.2fs. "
        "WHERE: eval_llm_latency()",
        model_name, p50, p95, p99,
    )
    return results


def _safe_latency_results(
    model_name: str, params: dict[str, float], n_samples: int
) -> list[EvalResult]:
    """Ejecuta la simulacion de latencia capturando excepciones.

    Args:
        model_name: Nombre del modelo simulado.
        params: Media y desviacion de la distribucion log-normal.
        n_samples: Numero de muestras a generar.

    Returns:
        Lista de EvalResult (vacia si la simulacion falla).
    """
    try:
        return _latency_model_results(model_name, params, n_samples)
    except Exception:
        logger.exception(
            "[eval_llm] Error simulando latencia para modelo %s. "
            "WHERE: eval_llm_latency() | WHAT: fallo en generacion de muestras | WHY: excepcion.",
            model_name,
        )
        return []


def eval_llm_latency() -> list[EvalResult]:
    """Mide los percentiles de latencia P50, P95 y P99 del LLM.

    Simula tiempos de respuesta para distintos modelos con distribuciones
    realistas (log-normal) que replican el comportamiento observado en
    sistemas de produccion.

    Incluye latencia de red, procesamiento y generacion de tokens.

    Returns:
        List[EvalResult] con tres resultados: P50, P95 y P99 en segundos.

    Raises:
        RuntimeError: Si no se pueden calcular los percentiles.
    """
    results: list[EvalResult] = []
    for model_name, params in _MODEL_LATENCY_PARAMS.items():
        results.extend(_safe_latency_results(model_name, params, _N_SAMPLES))
    return results


def _llm_cost_result(
    model_name: str, pricing: dict[str, float],
    input_tokens: int, output_tokens: int,
) -> tuple[EvalResult, float]:
    """Simula el costo de un modelo y construye su EvalResult.

    Args:
        model_name: Nombre del modelo.
        pricing: Tarifas de entrada y salida por token.
        input_tokens: Tokens de entrada promedio.
        output_tokens: Tokens de salida promedio.

    Returns:
        Tupla (EvalResult, total sin redondear).
    """
    input_cost = input_tokens * pricing["input"]
    output_cost = output_tokens * pricing["output"]
    total = input_cost + output_cost
    result = EvalResult(
        layer="llm", metric="cost", value=round(total, 6),
        threshold=_DEFAULT_THRESHOLDS["llm"]["cost"],
        timestamp=datetime.now(UTC).isoformat(),
        metadata={
            "model": model_name, "input_tokens": input_tokens,
            "output_tokens": output_tokens, "input_cost": round(input_cost, 8),
            "output_cost": round(output_cost, 8), "currency": "USD",
            "eval_type": "estimated",
        },
    )
    return result, total


def _safe_llm_cost_result(
    model_name: str, pricing: dict[str, float],
    input_tokens: int, output_tokens: int,
) -> tuple[EvalResult | None, float]:
    """Ejecuta la simulacion de costo capturando y registrando excepciones.

    Args:
        model_name: Nombre del modelo.
        pricing: Tarifas de entrada y salida por token.
        input_tokens: Tokens de entrada promedio.
        output_tokens: Tokens de salida promedio.

    Returns:
        Tupla (EvalResult o None, total sin redondear).
    """
    try:
        result, total = _llm_cost_result(
            model_name, pricing, input_tokens, output_tokens)
    except Exception:
        logger.exception(
            "[eval_llm] Error calculando costo para modelo %s. "
            "WHERE: eval_llm_cost() | WHAT: fallo en estimacion | WHY: excepcion.",
            model_name,
        )
        return None, 0.0
    logger.info(
        "[eval_llm] LLM cost %s: $%.6f/consulta (input: %d, output: %d tokens). "
        "WHERE: eval_llm_cost()",
        model_name, total, input_tokens, output_tokens)
    return result, total


def _llm_cost_average_result(avg_cost: float) -> EvalResult:
    """Construye el EvalResult del costo promedio global.

    Args:
        avg_cost: Costo promedio por modelo en USD.

    Returns:
        EvalResult con modelo 'average'.
    """
    return EvalResult(
        layer="llm", metric="cost", value=round(avg_cost, 6),
        threshold=_DEFAULT_THRESHOLDS["llm"]["cost"],
        metadata={"model": "average", "eval_type": "estimated_aggregated"},
    )


def eval_llm_cost() -> list[EvalResult]:
    """Estima el costo por token de distintos modelos del LLM.

    Calcula el costo estimado por consulta basado en tokens de entrada
    y salida, usando las tarifas publicas de cada proveedor (OpenAI,
    Anthropic, etc.) simuladas con valores realistas.

    Returns:
        List[EvalResult] con el costo estimado por modelo y un promedio global.

    Raises:
        ValueError: Si los parametros de costo son invalidos.
    """
    results: list[EvalResult] = []
    total_cost = 0.0
    for model_name, pricing in _PRICING_PER_MODEL.items():
        result, total = _safe_llm_cost_result(
            model_name, pricing, _AVG_INPUT_TOKENS, _AVG_OUTPUT_TOKENS)
        if result is None:
            continue
        results.append(result)
        total_cost += total
    # Costo promedio global
    if results:
        results.append(_llm_cost_average_result(total_cost / len(results)))
    return results
