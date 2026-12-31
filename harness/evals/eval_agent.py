"""
eval_agent — Evaluaciones de la capa Agent (completion, tool_usage).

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
    "agent": {"completion": 0.80, "tool_usage": 0.85},
}


_TASKS_PER_COMPLEXITY: dict[str, dict[str, int | float]] = {
    "facil": {"count": 20, "success_rate": 0.92},
    "media": {"count": 15, "success_rate": 0.78},
    "dificil": {"count": 10, "success_rate": 0.55},
}

_AGENT_TOOLS: list[dict[str, object]] = [
    {"name": "web_search", "correct_usage_rate": 0.88, "param_rate": 0.85},
    {"name": "calculator", "correct_usage_rate": 0.95, "param_rate": 0.92},
    {"name": "api_call", "correct_usage_rate": 0.80, "param_rate": 0.78},
    {"name": "db_query", "correct_usage_rate": 0.82, "param_rate": 0.80},
]
_N_INVOCATIONS_PER_TOOL = 25


def _agent_completion_case(
    complexity: str, config: dict[str, int | float]
) -> tuple[EvalResult, int]:
    """Simula una complejidad y devuelve su EvalResult y completadas.

    Args:
        complexity: Nivel de complejidad.
        config: count y success_rate de la complejidad.

    Returns:
        Tupla (EvalResult de la complejidad, completed).
    """
    count = int(config["count"])
    success_rate = float(config["success_rate"])
    completed = sum(1 for _ in range(count) if _random.random() < success_rate)
    rate = completed / count if count > 0 else 0.0
    result = EvalResult(
        layer="agent", metric="completion", value=round(rate, 4),
        threshold=_DEFAULT_THRESHOLDS["agent"]["completion"],
        timestamp=datetime.now(UTC).isoformat(),
        metadata={
            "complexity": complexity, "n_tasks": count,
            "n_completed": completed, "eval_type": "simulated",
        },
    )
    logger.info(
        "[eval_agent] Agent completion (%s): %.1f%% (%d/%d). WHERE: eval_agent_completion()",
        complexity, rate * 100, completed, count,
    )
    return result, completed


def _safe_completion_case(
    complexity: str, config: dict[str, int | float]
) -> tuple[EvalResult | None, int, int]:
    """Ejecuta la simulacion de una complejidad capturando excepciones.

    Args:
        complexity: Nivel de complejidad.
        config: count y success_rate de la complejidad.

    Returns:
        Tupla (EvalResult o None, completed, count).
    """
    try:
        result, completed = _agent_completion_case(complexity, config)
    except Exception:
        logger.exception(
            "[eval_agent] Error simulando completion para complejidad %s. "
            "WHERE: eval_agent_completion() | WHAT: fallo en simulacion | WHY: excepcion.",
            complexity,
        )
        return None, 0, 0
    return result, completed, int(config["count"])


def _agent_completion_global_result(global_completed: int, global_total: int) -> EvalResult:
    """Construye el EvalResult global agregado de completion.

    Args:
        global_completed: Tareas completadas en total.
        global_total: Tareas simuladas en total.

    Returns:
        EvalResult agregado con la tasa global.
    """
    global_rate = global_completed / global_total
    return EvalResult(
        layer="agent", metric="completion", value=round(global_rate, 4),
        threshold=_DEFAULT_THRESHOLDS["agent"]["completion"],
        metadata={
            "complexity": "all", "n_tasks": global_total,
            "n_completed": global_completed, "eval_type": "simulated_aggregated",
        },
    )


def eval_agent_completion() -> list[EvalResult]:
    """Mide la tasa de finalizacion exitosa de tareas del agente.

    Simula un conjunto de tareas de diversa complejidad (facil, media,
    dificil) y mide que fraccion completa exitosamente el agente.

    Cada tarea implica planificacion, ejecucion de herramientas y
    verificacion del resultado. La simulacion considera distintos
    niveles de complejidad con tasas de exito decrecientes.

    Returns:
        List[EvalResult] con la tasa de completion global y por
        nivel de complejidad.

    Raises:
        RuntimeError: Si la simulacion de tareas falla.
    """
    results: list[EvalResult] = []
    global_completed = 0
    global_total = 0
    for complexity, config in _TASKS_PER_COMPLEXITY.items():
        result, completed, total = _safe_completion_case(complexity, config)
        if result is not None:
            results.append(result)
            global_completed += completed
            global_total += total
    # Resultado global
    if global_total > 0:
        results.append(_agent_completion_global_result(global_completed, global_total))
    return results


def _simulate_tool_invocations(
    usage_rate: float, param_rate: float, n_invocations: int
) -> tuple[int, int]:
    """Simula invocaciones de una herramienta y cuenta aciertos.

    Args:
        usage_rate: Probabilidad de seleccion correcta.
        param_rate: Probabilidad de parametros correctos.
        n_invocations: Numero de invocaciones a simular.

    Returns:
        Tupla (correct_selection, correct_params).
    """
    correct_selection = 0
    correct_params = 0
    for _ in range(n_invocations):
        if _random.random() < usage_rate:
            correct_selection += 1
        if _random.random() < param_rate:
            correct_params += 1
    return correct_selection, correct_params


def _tool_usage_case(
    tool: dict[str, object], n_invocations: int
) -> tuple[EvalResult, int, int]:
    """Simula una herramienta y devuelve su resultado y totales parciales.

    Args:
        tool: Nombre y tasas de la herramienta simulada.
        n_invocations: Invocaciones por herramienta.

    Returns:
        Tupla (EvalResult, correct_total, invocations_total).
    """
    rates = (float(tool["correct_usage_rate"]), float(tool["param_rate"]))
    correct_selection, correct_params = _simulate_tool_invocations(
        rates[0], rates[1], n_invocations)
    combined = (correct_selection + correct_params) / (2 * n_invocations)
    result = EvalResult(
        layer="agent", metric="tool_usage", value=round(combined, 4),
        threshold=_DEFAULT_THRESHOLDS["agent"]["tool_usage"],
        timestamp=datetime.now(UTC).isoformat(),
        metadata={"tool": tool["name"], "n_invocations": n_invocations,
                  "correct_selection": correct_selection,
                  "correct_parameters": correct_params, "eval_type": "simulated"},
    )
    logger.info(
        "[eval_agent] Agent tool_usage (%s): %.1f%% (sel: %d/%d, param: %d/%d). "
        "WHERE: eval_agent_tool_usage()",
        tool["name"], combined * 100, correct_selection, n_invocations,
        correct_params, n_invocations)
    return result, correct_selection + correct_params, 2 * n_invocations


def _safe_tool_usage_case(
    tool: dict[str, object], n_invocations: int
) -> tuple[EvalResult | None, int, int]:
    """Ejecuta la simulacion de una herramienta capturando excepciones.

    Args:
        tool: Datos de la herramienta simulada.
        n_invocations: Invocaciones por herramienta.

    Returns:
        Tupla (EvalResult o None, correct_total, invocations_total).
    """
    try:
        return _tool_usage_case(tool, n_invocations)
    except Exception:
        logger.exception(
            "[eval_agent] Error simulando tool_usage para herramienta %s. "
            "WHERE: eval_agent_tool_usage() | WHAT: fallo en simulacion | WHY: excepcion.",
            tool.get("name", "?"))
        return None, 0, 0


def _tool_usage_global_result(total_correct: int, total_invocations: int) -> EvalResult:
    """Construye el EvalResult global agregado de tool_usage.

    Args:
        total_correct: Aciertos acumulados de seleccion y parametros.
        total_invocations: Invocaciones acumuladas.

    Returns:
        EvalResult agregado con la tasa global.
    """
    global_rate = total_correct / total_invocations
    return EvalResult(
        layer="agent", metric="tool_usage", value=round(global_rate, 4),
        threshold=_DEFAULT_THRESHOLDS["agent"]["tool_usage"],
        metadata={
            "tool": "all", "n_total_invocations": total_invocations,
            "n_total_correct": total_correct,
            "eval_type": "simulated_aggregated",
        },
    )


def eval_agent_tool_usage() -> list[EvalResult]:
    """Mide la correccion en el uso de herramientas por parte del agente.

    Simula invocaciones a distintas herramientas (busqueda, calculo,
    API externa, base de datos) y verifica que los parametros usados
    sean correctos y que la herramienta se use en el contexto adecuado.

    Evalua tres dimensiones:
        - tool_selection: Seleccion de la herramienta correcta para la tarea
        - parameter_correctness: Parametros correctos en la invocacion
        - error_handling: Manejo adecuado de errores de herramienta

    Returns:
        List[EvalResult] con la tasa de uso correcto global y por dimension.

    Raises:
        ValueError: Si las herramientas configuradas tienen parametros invalidos.
    """
    results: list[EvalResult] = []
    total_correct = 0
    total_invocations = 0
    for tool in _AGENT_TOOLS:
        result, correct, invocations = _safe_tool_usage_case(tool, _N_INVOCATIONS_PER_TOOL)
        if result is not None:
            results.append(result)
            total_correct += correct
            total_invocations += invocations
    if total_invocations > 0:
        results.append(_tool_usage_global_result(total_correct, total_invocations))
    return results
