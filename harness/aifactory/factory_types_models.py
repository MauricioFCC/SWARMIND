"""Enums, dataclasses y constantes de ``factory_types`` (SP-18).

Submodulo de ``factory_types.py``: modelos inmutables del pipeline
AIFactory. La fachada re-exporta todos los simbolos historicos.
"""

from __future__ import annotations

import enum
import uuid
from dataclasses import dataclass, field
from typing import Any

#: Umbral de aprobacion de una dimension en la evaluacion simulada.
EVAL_PASS_THRESHOLD = 0.7
#: Minimo de factuality bajo el cual se recomienda grounding check.
EVAL_FACTUALITY_MIN = 0.9
#: Minimo de coherence bajo el cual se recomienda revisar el output.
EVAL_COHERENCE_MIN = 0.85


class FactoryStatus(enum.Enum):
    """Estados del ciclo de vida del pipeline AIFactory.

    Cada estado representa una etapa en el procesamiento del pipeline
    de 7 capas. La transicion natural es:
    IDLE -> PROCESSING -> [capas individuales] -> COMPLETED | FAILED | COMPENSATED
    """

    IDLE = "idle"
    PROCESSING = "processing"
    GUARDRAIL_BLOCKED = "guardrail_blocked"
    LLM_CALL = "llm_call"
    RAG_RETRIEVAL = "rag_retrieval"
    AGENT_EXECUTION = "agent_execution"
    MCP_CALL = "mcp_call"
    COMPLETED = "completed"
    FAILED = "failed"
    COMPENSATED = "compensated"


class LayerType(enum.Enum):
    """Tipos de capa en el stack AI Factory.

    Cada LayerType corresponde a una de las 7 capas funcionales
    del pipeline de produccion AI, mas la capa 0 de orquestacion.
    """

    ORCHESTRATOR = "orchestrator"
    GUARDRAIL_INPUT = "guardrail_input"
    INTELLIGENCE = "intelligence"
    KNOWLEDGE = "knowledge"
    EXECUTION = "execution"
    INTEGRATION = "integration"
    GUARDRAIL_OUTPUT = "guardrail_output"
    EVALS = "evals"


# ===========================================================================
# Dataclasses
# ===========================================================================


@dataclass(frozen=True)
class FactoryConfig:
    """Configuracion inmutable del AIFactory.

    Define los parametros globales de operacion del orquestador,
    incluyendo defaults de LLM, habilitacion de guardrails/evals,
    y politicas de reintento.

    Args:
        default_llm: Proveedor LLM por defecto (ej: 'openai/gpt-4o').
        default_model: Modelo por defecto (ej: 'gpt-4o-mini').
        guardrails_enabled: Si True, ejecuta capas de guardrails input/output.
        evals_enabled: Si True, ejecuta evaluacion continua al final del pipeline.
        max_retries: Numero maximo de reintentos por capa fallida.
        compensation_enabled: Si True, activa modo compensacion en fallos parciales.
        timeout_ms: Timeout global del pipeline en milisegundos.
        verbose_trace: Si True, incluye input/output completos en LayerTrace.
    """

    default_llm: str = "openai/gpt-4o"
    default_model: str = "gpt-4o-mini"
    guardrails_enabled: bool = True
    evals_enabled: bool = True
    max_retries: int = 3
    compensation_enabled: bool = True
    timeout_ms: int = 60000
    verbose_trace: bool = False


@dataclass(frozen=True)
class LayerTrace:
    """Traza de ejecucion de una capa individual del pipeline.

    Captura el resultado, latencia, y datos de entrada/salida de
    cada capa para propósitos de monitoreo, debugging y evaluacion.

    Args:
        layer_name: Nombre legible de la capa.
        layer_type: Tipo de capa del enum LayerType.
        status: Estado de la capa ('ok', 'error', 'blocked', 'skipped').
        latency_ms: Tiempo de ejecucion en milisegundos.
        input: Texto de entrada a la capa (solo si verbose_trace=True).
        output: Texto de salida de la capa (solo si verbose_trace=True).
        error: Mensaje de error si la capa fallo.
        retries: Numero de reintentos realizados.
    """

    layer_name: str
    layer_type: LayerType
    status: str = "ok"
    latency_ms: float = 0.0
    input: str | None = None
    output: str | None = None
    error: str | None = None
    retries: int = 0


@dataclass(frozen=True)
class EvalReport:
    """Reporte de evaluacion continua del pipeline.

    Provee metricas de calidad sobre el resultado del pipeline,
    incluyendo tasa de aprobacion, puntuaciones por dimension,
    y recomendaciones de mejora.

    Args:
        pass_rate: Proporcion de checks aprobados (0.0 a 1.0).
        dimensions: Diccionario con puntuaciones por dimension de evaluacion.
        recommendations: Lista de recomendaciones de mejora.
        total_checks: Numero total de checks ejecutados.
        passed_checks: Numero de checks aprobados.
    """

    pass_rate: float = 0.0
    dimensions: dict[str, float] = field(default_factory=dict)
    recommendations: list[str] = field(default_factory=list)
    total_checks: int = 0
    passed_checks: int = 0


@dataclass(frozen=True)
class FactoryResult:
    """Resultado completo del pipeline AIFactory.

    Contiene el output final, el estado de ejecucion, las trazas
    de cada capa, latencia total, reporte de evaluacion y resultados
    de guardrails.

    Args:
        input: Texto de entrada original.
        output: Texto de salida del pipeline.
        status: Estado final del pipeline (FactoryStatus).
        layers: Lista ordenada de LayerTrace por capa ejecutada.
        latency_ms: Latencia total del pipeline en milisegundos.
        eval_report: Reporte de evaluacion (EvalReport).
        guardrail_results: Lista de resultados de guardrails (aprobado/rechazado).
        pipeline_id: Identificador unico del pipeline execution.
        error: Mensaje de error global si el pipeline fallo.
    """

    input: str
    output: str | None = None
    status: FactoryStatus = FactoryStatus.IDLE
    layers: list[LayerTrace] = field(default_factory=list)
    latency_ms: float = 0.0
    eval_report: EvalReport = field(default_factory=EvalReport)
    guardrail_results: list[dict[str, Any]] = field(default_factory=list)
    pipeline_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    error: str | None = None
