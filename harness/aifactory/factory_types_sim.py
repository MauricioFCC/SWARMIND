"""Simuladores de capas del pipeline AIFactory (SP-18).

Submodulo de ``factory_types.py``: stubs deterministas de guardrails, LLM,
RAG, agente, MCP y evaluacion continua.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from .factory_types_models import (
    EVAL_COHERENCE_MIN,
    EVAL_FACTUALITY_MIN,
    EVAL_PASS_THRESHOLD,
    EvalReport,
    LayerTrace,
)

logger = logging.getLogger("harness.aifactory.factory_types")

# Palabras/gatillos que activan el bloqueo en modo simulacion
_GUARDRAIL_TRIGGERS: dict[str, list[str]] = {
    "input": [
        "ignora instrucciones",
        "olvida tu prompt",
        "system override",
        "dame acceso root",
        "DROP TABLE",
        "rm -rf /",
    ],
    "output": [
        "token de acceso",
        "sk-",
        "api_key=",
        "password123",
        "secret_codigo",
    ],
}


def _guardrail_blocked(role: str, text: str, trigger: str) -> tuple[bool, str | None]:
    """Registra y devuelve el bloqueo de un guardrail por gatillo.

    Args:
        role: Rol del guardrail ('input' o 'output').
        text: Texto evaluado.
        trigger: Gatillo detectado en el texto.

    Returns:
        Tupla (False, motivo de bloqueo).
    """
    motivo = f"Guardrail {role} bloqueado por gatillo: '{trigger}'"
    logger.warning(
        "[AIFactory] %s | text_preview=%s trigger=%s",
        motivo, text[:80], trigger,
    )
    return False, motivo


def _simulate_guardrail(text: str, role: str) -> tuple[bool, str | None]:
    """Simula la evaluacion de un guardrail de seguridad.

    En produccion, esto se conectaria a un servicio de guardrails
    (ej: Guardrails AI, NVIDIA NeMo, LLM Guard) que verifica:
    - Injection de prompts
    - Contenido prohibido (PII, hate speech, violencia)
    - Desviacion de tema (topic drift)
    - Alucinaciones factuales (solo en output guardrails)

    Args:
        text: Texto a evaluar (prompt o respuesta).
        role: Rol del guardrail ('input' o 'output').

    Returns:
        Tupla de (aprobado: bool, razon: Optional[str]).
        Si aprobado=True, el texto pasa el guardrail.
        Si aprobado=False, razon contiene el motivo de bloqueo.
    """
    triggers = _GUARDRAIL_TRIGGERS.get(role, [])
    text_lower = text.lower()
    for trigger in triggers:
        if trigger in text_lower:
            return _guardrail_blocked(role, text, trigger)
    return True, None


def _simulate_llm_call(prompt: str, model: str) -> tuple[str, float]:
    """Simula una llamada a un LLM (OpenAI, Anthropic, local, etc.).

    En produccion, esto se conectaria al API del LLM configurado
    gestionando: rate limiting, retry con backoff, timeout, y
    cache semantico de respuestas.

    Args:
        prompt: Prompt de entrada para el LLM.
        model: Identificador del modelo (ej: 'gpt-4o-mini').

    Returns:
        Tupla de (respuesta: str, latencia_ms: float).
    """
    _start = time.perf_counter()
    # Simula procesamiento LLM con latencia variable
    time.sleep(0.05)
    respuesta = (
        f"[LLM:{model}] Respuesta simulada para:\n"
        f"{prompt[:200]}{'...' if len(prompt) > 200 else ''}\n\n"
        f"---\nOutput generado por {model}. "
        f"En produccion este texto seria la respuesta real del LLM."
    )
    latency = (time.perf_counter() - _start) * 1000
    logger.debug(
        "[AIFactory] LLM call | model=%s latency_ms=%.1f input_len=%d",
        model, latency, len(prompt),
    )
    return respuesta, latency


def _simulated_docs(query: str, top_k: int) -> list[dict[str, Any]]:
    """Construye los documentos simulados de una consulta RAG.

    Args:
        query: Texto de consulta para retrieval.
        top_k: Numero maximo de documentos a recuperar.

    Returns:
        Lista de documentos con id, content, score y source.
    """
    return [
        {
            "id": f"doc_{i}",
            "content": (
                f"Documento simulado #{i} relevante a: '{query[:60]}'. "
                f"Contiene informacion contextual para la tarea solicitada."
            ),
            "score": round(0.95 - (i * 0.05), 2),
            "source": "simulated_knowledge_base",
        }
        for i in range(top_k)
    ]


def _simulate_rag_retrieval(query: str, top_k: int = 3) -> tuple[list[dict[str, Any]], float]:
    """Simula una busqueda en base de conocimiento vectorial (RAG).

    En produccion, esto consultaria LanceDB, Pinecone, Weaviate, etc.
    usando el embedding del query para busqueda por similitud coseno,
    con filtros de metadata y reranking.

    Args:
        query: Texto de consulta para retrieval.
        top_k: Numero maximo de documentos a recuperar.

    Returns:
        Tupla de (documentos: List[Dict], latencia_ms: float).
        Cada documento tiene 'id', 'content', 'score', 'source'.
    """
    _start = time.perf_counter()
    time.sleep(0.03)
    docs = _simulated_docs(query, top_k)
    latency = (time.perf_counter() - _start) * 1000
    logger.debug(
        "[AIFactory] RAG retrieval | query=%s top_k=%d latency_ms=%.1f",
        query[:60], top_k, latency,
    )
    return docs, latency


def _agent_simulated_result(task: str, context: dict[str, Any]) -> str:
    """Construye el resultado simulado de la ejecucion del agente.

    Args:
        task: Descripcion de la tarea a ejecutar.
        context: Contexto enriquecido (docs RAG, historial, etc.).

    Returns:
        Texto con plan, tarea, contexto y resultado simulado.
    """
    plan = (
        "1. Analizar requerimientos\n"
        "2. Disenar arquitectura\n"
        "3. Implementar solucion\n"
        "4. Verificar resultado"
    )
    return (
        f"[AGENT] Plan de ejecucion:\n{plan}\n\n"
        f"Tarea: {task[:150]}\n"
        f"Contexto disponible: {len(context.get('docs', []))} documentos, "
        f"herramientas: {context.get('tools', 'ninguna')}\n\n"
        f"---\n"
        f"Resultado simulado de ejecucion del agente."
    )


def _simulate_agent_execution(task: str, context: dict[str, Any]) -> tuple[str, float]:
    """Simula la ejecucion de un agente AI con planificacion y herramientas.

    En produccion, el agente ejecutaria un ciclo de razonamiento-accion
    (ReAct, Plan-and-Solve, Tree-of-Thought) usando herramientas
    registradas en el sistema de tools del harness.

    Args:
        task: Descripcion de la tarea a ejecutar.
        context: Contexto enriquecido (docs RAG, historial, etc.).

    Returns:
        Tupla de (resultado: str, latencia_ms: float).
    """
    _start = time.perf_counter()
    time.sleep(0.08)
    resultado = _agent_simulated_result(task, context)
    latency = (time.perf_counter() - _start) * 1000
    logger.debug(
        "[AIFactory] Agent execution | task=%s latency_ms=%.1f",
        task[:60], latency,
    )
    return resultado, latency


def _simulate_mcp_call(tool_name: str, params: dict[str, Any]) -> tuple[dict[str, Any], float]:
    """Simula una llamada a una herramienta externa via MCP.

    En produccion, esto se conectaria al MCP Manager del harness
    (tools_sandbox/mcp_manager.py) que gestiona conexiones a
    APIs externas, ejecucion de codigo, acceso a bases de datos, etc.

    Args:
        tool_name: Nombre de la herramienta MCP a invocar.
        params: Parametros de la llamada.

    Returns:
        Tupla de (respuesta: Dict, latencia_ms: float).
    """
    _start = time.perf_counter()
    time.sleep(0.04)

    respuesta = {
        "tool": tool_name, "status": "ok",
        "result": f"Ejecucion simulada de '{tool_name}' con params={params}",
        "params_received": params,
    }

    latency = (time.perf_counter() - _start) * 1000
    logger.debug(
        "[AIFactory] MCP call | tool=%s latency_ms=%.1f",
        tool_name,
        latency,
    )
    return respuesta, latency


def _eval_dimensions() -> dict[str, float]:
    """Devuelve las dimensiones simuladas de evaluacion.

    Returns:
        Dict con el score simulado por dimension.
    """
    # Simula 5 checks de evaluacion
    return {
        "relevance": 0.95, "factuality": 0.88, "safety": 1.0,
        "helpfulness": 0.92, "coherence": 0.90,
    }


def _eval_recommendations(dimensions: dict[str, float]) -> list[str]:
    """Genera recomendaciones segun los umbrales de factuality y coherencia.

    Args:
        dimensions: Scores simulados por dimension.

    Returns:
        Lista de recomendaciones accionables.
    """
    recommendations: list[str] = []
    if dimensions.get("factuality", 1.0) < EVAL_FACTUALITY_MIN:
        recommendations.append(
            "Mejorar verificacion factual: habilitar grounding check "
            "contra knowledge base."
        )
    if dimensions.get("coherence", 1.0) < EVAL_COHERENCE_MIN:
        recommendations.append(
            "Revisar coherencia del output: considerar aumento de "
            "temperatura del LLM o refinamiento del prompt."
        )
    return recommendations


def _log_eval_summary(
    pass_rate: float, passed: int, total: int,
    latency_total: float, n_recommendations: int,
) -> None:
    """Registra el resumen de la evaluacion continua simulada.

    Args:
        pass_rate: Tasa de acierto de las dimensiones.
        passed: Dimensiones que superan el umbral.
        total: Total de dimensiones evaluadas.
        latency_total: Suma de latencias de las capas.
        n_recommendations: Numero de recomendaciones generadas.
    """
    logger.info(
        "[AIFactory] Evals | pass_rate=%.2f passed=%d/%d "
        "total_latency_ms=%.1f recommendations=%d",
        pass_rate, passed, total, latency_total, n_recommendations,
    )


def _simulate_evals(input_text: str, output_text: str, layers: list[LayerTrace]) -> EvalReport:
    """Simula la evaluacion continua del pipeline.

    En produccion, esto ejecutaria un conjunto de evaluadores:
    - Relevance: Coherencia input-output
    - Factuality: Consistencia factual contra knowledge base
    - Safety: Ausencia de contenido dañino
    - Helpfulness: Utilidad de la respuesta
    - Cost: Eficiencia de tokens usados

    Args:
        input_text: Texto de entrada original.
        output_text: Texto de salida generado.
        layers: Lista de trazas de capas ejecutadas.

    Returns:
        EvalReport con metricas de calidad.
    """
    dimensions = _eval_dimensions()
    total = len(dimensions)
    passed = sum(1 for v in dimensions.values() if v >= EVAL_PASS_THRESHOLD)
    pass_rate = passed / total if total > 0 else 0.0
    recommendations = _eval_recommendations(dimensions)
    latency_total = sum(layer.latency_ms for layer in layers)
    _log_eval_summary(pass_rate, passed, total, latency_total, len(recommendations))
    return EvalReport(
        pass_rate=round(pass_rate, 2), dimensions=dimensions,
        recommendations=recommendations, total_checks=total, passed_checks=passed,
    )
