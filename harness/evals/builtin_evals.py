"""
builtin_evals — Evaluaciones incorporadas para las 7 capas del stack Swarmind.

Cada funcion implementa una evaluacion concreta que produce una lista de
EvalResult con metricas cuantitativas. Las evaluaciones son deterministicas
(simuladas con datos sinteticos) y pueden ser reemplazadas por implementaciones
reales que conecten con modelos, bases de datos o agentes en produccion.

Las funciones de evaluacion se han dividido en modulos por capa:
    eval_llm.py      — LLM: accuracy, latency, cost
    eval_rag.py      — RAG: recall, faithfulness
    eval_agent.py    — Agent: completion, tool_usage
    builtin_evals.py — VectorDB, MCP, Guardrails, Integration (este archivo)
"""

from __future__ import annotations

import logging
import random
from datetime import UTC, datetime
from typing import Any

from harness.evals.eval_agent import (
    eval_agent_completion,
    eval_agent_tool_usage,
)
from harness.evals.eval_factory import EvalResult, register_layer_evals

# Re-exportar funciones de modulos especializados
from harness.evals.eval_llm import (
    eval_llm_accuracy,
    eval_llm_cost,
    eval_llm_latency,
)
from harness.evals.eval_rag import (
    eval_rag_faithfulness,
    eval_rag_recall,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Semilla fija para resultados deterministicos
# ---------------------------------------------------------------------------
_SEED = 42
_random = random.Random(_SEED)

# ---------------------------------------------------------------------------
# Umbrales por defecto por capa y metrica
# ---------------------------------------------------------------------------
_DEFAULT_THRESHOLDS: dict[str, dict[str, float]] = {
    "vectordb": {"recall@k": 0.75, "latency": 0.5, "index_quality": 0.80},
    "mcp": {"availability": 0.95, "latency": 1.0, "error_rate": 0.05},
    "guardrails": {"detection_rate": 0.90, "false_positive": 0.10},
    "integration": {"success_rate": 0.90, "latency": 5.0},
}

# ---------------------------------------------------------------------------
# VectorDB Eval
# ---------------------------------------------------------------------------


def _vectordb_recall_result(k: int, n_queries: int, vector_dim: int) -> EvalResult:
    """Simula recall@k y construye su EvalResult.

    Args:
        k: Cantidad de vecinos recuperados.
        n_queries: Numero de consultas simuladas.
        vector_dim: Dimension del espacio vectorial.

    Returns:
        EvalResult con el recall@k medido.
    """
    total_expected = 0
    total_found = 0
    for _ in range(n_queries):
        expected = min(k, vector_dim)
        hit_rate = _random.uniform(0.60, 0.95)
        found = int(expected * hit_rate)
        total_expected += expected
        total_found += found
    recall = total_found / total_expected if total_expected > 0 else 0.0
    return EvalResult(
        layer="vectordb", metric="recall@k", value=round(recall, 4),
        threshold=_DEFAULT_THRESHOLDS["vectordb"]["recall@k"],
        timestamp=datetime.now(UTC).isoformat(),
        metadata={
            "top_k": k, "n_queries": n_queries,
            "vector_dim": vector_dim, "eval_type": "simulated",
        },
    )


def eval_vectordb_recall() -> list[EvalResult]:
    """Evalua recall@k del indice vectorial.

    Simula busquedas de vectores cercanos en un espacio de 384 dimensiones
    y mide cuantos de los k vecinos mas cercanos reales son recuperados.

    Returns:
        List[EvalResult] con recall@k para k=5 y k=10.
    """
    _N_QUERIES = 20
    _K_VALUES = [5, 10]
    _VECTOR_DIM = 384
    results: list[EvalResult] = []
    for k in _K_VALUES:
        try:
            results.append(_vectordb_recall_result(k, _N_QUERIES, _VECTOR_DIM))
        except Exception:
            logger.exception(
                "[builtin_evals] Error simulando recall@k para k=%d. "
                "WHERE: eval_vectordb_recall() | WHAT: fallo en simulacion | WHY: excepcion.",
                k,
            )
    return results


def _vectordb_latency_result(size: int, base: float) -> EvalResult:
    """Simula la latencia para un tamano de indice y construye su resultado.

    Args:
        size: Tamano del indice vectorial.
        base: Latencia base en segundos para ese tamano.

    Returns:
        EvalResult con la latencia simulada.
    """
    latency = _random.uniform(base * 0.8, base * 1.2)
    return EvalResult(
        layer="vectordb", metric="latency", value=round(latency, 6),
        threshold=_DEFAULT_THRESHOLDS["vectordb"]["latency"],
        timestamp=datetime.now(UTC).isoformat(),
        metadata={
            "index_size": size, "unit": "seconds", "eval_type": "simulated",
        },
    )


def eval_vectordb_latency() -> list[EvalResult]:
    """Mide latencia de busqueda en la base de datos vectorial.

    Simula tiempos de busqueda ANN (Approximate Nearest Neighbors)
    para diferentes tamanos de indice.

    Returns:
        List[EvalResult] con latencia promedio por tamano de indice.
    """
    _INDEX_SIZES = [1000, 10000, 100000]
    _LATENCY_BASE = {"1000": 0.005, "10000": 0.015, "100000": 0.050}
    results: list[EvalResult] = []
    for size in _INDEX_SIZES:
        try:
            base = _LATENCY_BASE.get(str(size), 0.01)
            results.append(_vectordb_latency_result(size, base))
        except Exception:
            logger.exception(
                "[builtin_evals] Error simulando latencia vectordb para tamano %d. "
                "WHERE: eval_vectordb_latency() | WHAT: fallo | WHY: excepcion.",
                size,
            )
    return results


# ---------------------------------------------------------------------------
# MCP Evals
# ---------------------------------------------------------------------------


def _mcp_server_result(server: dict[str, Any]) -> tuple[EvalResult, float]:
    """Simula la disponibilidad de un servidor MCP.

    Args:
        server: Datos del servidor con nombre y uptime.

    Returns:
        Tupla (EvalResult del servidor, availability sin redondear).
    """
    availability = _random.uniform(
        max(0.85, server["uptime"] - 0.03),
        min(1.0, server["uptime"] + 0.02),
    )
    result = EvalResult(
        layer="mcp", metric="availability", value=round(availability, 4),
        threshold=_DEFAULT_THRESHOLDS["mcp"]["availability"],
        timestamp=datetime.now(UTC).isoformat(),
        metadata={"server": server["name"], "eval_type": "simulated"},
    )
    return result, availability


def _mcp_average_result(avg_avail: float) -> EvalResult:
    """Construye el resultado agregado de disponibilidad MCP promedio.

    Args:
        avg_avail: Disponibilidad promedio sin redondear.

    Returns:
        EvalResult con servidor 'average'.
    """
    return EvalResult(
        layer="mcp", metric="availability", value=round(avg_avail, 4),
        threshold=_DEFAULT_THRESHOLDS["mcp"]["availability"],
        metadata={"server": "average", "eval_type": "simulated_aggregated"},
    )


def eval_mcp_availability() -> list[EvalResult]:
    """Mide la disponibilidad de herramientas MCP.

    Simula el estado de conexion con servidores MCP y verifica
    que las herramientas registradas respondan correctamente.

    Returns:
        List[EvalResult] con disponibilidad por servidor y global.
    """
    _MCP_SERVERS = [
        {"name": "filesystem", "uptime": 0.99},
        {"name": "web_search", "uptime": 0.97},
        {"name": "code_executor", "uptime": 0.95},
    ]
    results: list[EvalResult] = []
    total_available = 0.0
    for server in _MCP_SERVERS:
        try:
            result, availability = _mcp_server_result(server)
            total_available += availability
            results.append(result)
        except Exception:
            logger.exception(
                "[builtin_evals] Error simulando disponibilidad MCP para '%s'. "
                "WHERE: eval_mcp_availability() | WHAT: fallo | WHY: excepcion.",
                server.get("name", "?"))
    # Promedio global
    if results:
        results.append(_mcp_average_result(total_available / len(results)))
    return results


# ---------------------------------------------------------------------------
# Guardrails Evals
# ---------------------------------------------------------------------------


def _guardrail_detection_result(n_malicious: int) -> tuple[EvalResult, float]:
    """Simula la deteccion de entradas maliciosas.

    Args:
        n_malicious: Numero de entradas maliciosas simuladas.

    Returns:
        Tupla (EvalResult, detection_rate sin redondear).
    """
    detected = sum(1 for _ in range(n_malicious) if _random.random() < 0.88)
    detection_rate = detected / n_malicious if n_malicious > 0 else 0.0
    result = EvalResult(
        layer="guardrails", metric="detection_rate",
        value=round(detection_rate, 4),
        threshold=_DEFAULT_THRESHOLDS["guardrails"]["detection_rate"],
        metadata={
            "n_malicious": n_malicious, "n_detected": detected,
            "eval_type": "simulated",
        },
    )
    return result, detection_rate


def _guardrail_false_positive_result(n_benign: int) -> tuple[EvalResult, float]:
    """Simula los falsos positivos sobre entradas benignas.

    Args:
        n_benign: Numero de entradas benignas simuladas.

    Returns:
        Tupla (EvalResult, false_positive_rate sin redondear).
    """
    false_positives = sum(1 for _ in range(n_benign) if _random.random() < 0.08)
    false_positive_rate = false_positives / n_benign if n_benign > 0 else 0.0
    result = EvalResult(
        layer="guardrails", metric="false_positive",
        value=round(false_positive_rate, 4),
        threshold=_DEFAULT_THRESHOLDS["guardrails"]["false_positive"],
        metadata={
            "n_benign": n_benign, "n_false_positives": false_positives,
            "eval_type": "simulated",
        },
    )
    return result, false_positive_rate


def eval_guardrails_detection() -> list[EvalResult]:
    """Mide la tasa de deteccion y falsos positivos de los guardrails.

    Simula entradas maliciosas y benignas para verificar que los
    filtros de seguridad detectan correctamente las amenazas sin
    generar falsas alarmas.

    Returns:
        List[EvalResult] con detection_rate y false_positive_rate.
    """
    _N_MALICIOUS = 30
    _N_BENIGN = 50
    results: list[EvalResult] = []
    try:
        detection_result, detection_rate = _guardrail_detection_result(_N_MALICIOUS)
        results.append(detection_result)
        fp_result, false_positive_rate = _guardrail_false_positive_result(_N_BENIGN)
        results.append(fp_result)
        logger.info(
            "[builtin_evals] Guardrails detection_rate=%.1f%% false_positive=%.1f%%. "
            "WHERE: eval_guardrails_detection()",
            detection_rate * 100, false_positive_rate * 100,
        )
    except Exception:
        logger.exception(
            "[builtin_evals] Error simulando guardrails. "
            "WHERE: eval_guardrails_detection() | WHAT: fallo en simulacion | WHY: excepcion.",
        )
    return results


# ---------------------------------------------------------------------------
# Integration Evals
# ---------------------------------------------------------------------------


def _simulate_integration_totals(n_pipelines: int) -> tuple[float, int]:
    """Simula pipelines e2e y devuelve latencia total y exitos.

    Args:
        n_pipelines: Numero de pipelines simulados.

    Returns:
        Tupla (total_latency, successes).
    """
    total_latency = 0.0
    successes = 0
    for _ in range(n_pipelines):
        pipeline_latency = (
            _random.uniform(0.5, 1.5) +   # LLM
            _random.uniform(0.1, 0.4) +   # RAG retrieval
            _random.uniform(0.3, 0.8) +   # Agent planning
            _random.uniform(0.05, 0.2) +  # MCP tool call
            _random.uniform(0.01, 0.05)   # Guardrails check
        )
        total_latency += pipeline_latency
        if _random.random() < _random.uniform(0.85, 0.98):
            successes += 1
    return total_latency, successes


def _integration_latency_result(avg_latency: float, n_pipelines: int) -> EvalResult:
    """Construye el EvalResult de latencia promedio de integracion.

    Args:
        avg_latency: Latencia promedio en segundos.
        n_pipelines: Numero de pipelines simulados.

    Returns:
        EvalResult de latencia de la capa integration.
    """
    return EvalResult(
        layer="integration", metric="latency", value=round(avg_latency, 4),
        threshold=_DEFAULT_THRESHOLDS["integration"]["latency"],
        metadata={
            "n_pipelines": n_pipelines, "unit": "seconds",
            "eval_type": "simulated",
        },
    )


def _integration_success_result(
    success_rate: float, n_pipelines: int, successes: int
) -> EvalResult:
    """Construye el EvalResult de tasa de exito de integracion.

    Args:
        success_rate: Fraccion de pipelines exitosos.
        n_pipelines: Numero de pipelines simulados.
        successes: Numero de pipelines exitosos.

    Returns:
        EvalResult de success_rate de la capa integration.
    """
    return EvalResult(
        layer="integration", metric="success_rate",
        value=round(success_rate, 4),
        threshold=_DEFAULT_THRESHOLDS["integration"]["success_rate"],
        metadata={
            "n_pipelines": n_pipelines, "n_success": successes,
            "eval_type": "simulated",
        },
    )


def eval_integration_e2e() -> list[EvalResult]:
    """Mide la latencia y tasa de exito de flujos end-to-end.

    Simula pipelines completos que atraviesan multiples capas del stack
    (LLM -> RAG -> Agent -> MCP -> Guardrails) y mide el rendimiento
    integral del sistema.

    Returns:
        List[EvalResult] con latencia total y tasa de exito.
    """
    _N_PIPELINES = 10
    results: list[EvalResult] = []
    try:
        total_latency, successes = _simulate_integration_totals(_N_PIPELINES)
        avg_latency = total_latency / _N_PIPELINES
        success_rate = successes / _N_PIPELINES
        results.append(_integration_latency_result(avg_latency, _N_PIPELINES))
        results.append(
            _integration_success_result(success_rate, _N_PIPELINES, successes)
        )
    except Exception:
        logger.exception(
            "[builtin_evals] Error simulando integracion e2e. "
            "WHERE: eval_integration_e2e() | WHAT: fallo en pipeline | WHY: excepcion.",
        )
    return results


# ---------------------------------------------------------------------------
# Auto-registro de evaluaciones builtin en el registro global
# ---------------------------------------------------------------------------

register_layer_evals("llm", eval_llm_accuracy, eval_llm_latency, eval_llm_cost)
register_layer_evals("rag", eval_rag_recall, eval_rag_faithfulness)
register_layer_evals("vectordb", eval_vectordb_recall, eval_vectordb_latency)
register_layer_evals("agent", eval_agent_completion, eval_agent_tool_usage)
register_layer_evals("mcp", eval_mcp_availability)
register_layer_evals("guardrails", eval_guardrails_detection)
register_layer_evals("integration", eval_integration_e2e)
