"""Tipos y constantes de ``TokenUsageTracker`` (SP-18).

Submodulo del paquete de medicion de tokens: dataclasses inmutables y
constantes de diagnostico extraidas de ``token_usage_tracker.py``. La
fachada re-exporta todos los simbolos para conservar la API historica.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from types import MappingProxyType

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------

# Memoria circular por defecto: cantidad maxima de registros retenidos.
MAX_RECORDS = 10000

# Umbral de alerta: si uso > ALERT_THRESHOLD * budget, se genera alerta.
ALERT_THRESHOLD = 0.8

# Salud de cache: hit_ratio < CACHE_HEALTH_MIN_RATIO con volumen
# >= min_input_tokens indica bug estructural (cache-buster).
# Frontera 2026: ProjectDiscovery 7% -> 84% hit = -59-70% spend.
CACHE_HEALTH_MIN_RATIO = 0.60

# Volumen minimo de input para que el diagnostico sea significativo.
CACHE_HEALTH_MIN_INPUT = 10000

# Mapeo de claves comunes de provider (OpenAI/Anthropic style) -> campos
# de UsageRecord. Se suma si varias claves mapean al mismo campo.
_PROVIDER_KEY_MAP: MappingProxyType[str, str] = MappingProxyType({
    "prompt_tokens": "input_tokens",
    "completion_tokens": "output_tokens",
    "cached_tokens": "cache_read_tokens",
    "cache_read_input_tokens": "cache_read_tokens",
    "cache_creation_input_tokens": "cache_write_tokens",
})


# ---------------------------------------------------------------------------
# Dataclasses inmutables
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class UsageRecord:
    """Registro de una llamada LLM con desglose de tokens.

    WHAT: Tupla inmutable que describe el uso de tokens de UNA llamada.
    WHY: La medicion por llamada es la unidad minima para detectar fugas
    de tokens por agente (hallazgo Anthropic 2026).
    WHERE: ``TokenUsageTracker.record`` / ``record_from_provider``.

    Attributes:
        agent: Identificador del agente (no vacio).
        model: Modelo LLM usado.
        input_tokens: Tokens de entrada (>= 0).
        output_tokens: Tokens de salida (>= 0).
        cache_read_tokens: Tokens leidos de cache de prompt (>= 0).
        cache_write_tokens: Tokens escritos a cache de prompt (>= 0).
        timestamp: Epoch (segundos) de la llamada.

    Raises:
        ValueError: Si ``agent`` esta vacio o ``input_tokens``/``output_tokens``
            (o cache) son negativos.
    """

    agent: str
    model: str
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    timestamp: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        """Valida el registro en el momento de la creacion (WHAT+WHY+WHERE)."""
        if not self.agent.strip():
            raise ValueError(
                f"WHAT: agent='{self.agent}' esta vacio. "
                f"WHY: cada registro debe pertenecer a un agente para agregar "
                f"por agente. "
                f"WHERE: UsageRecord.__post_init__"
            )
        for metric_name in ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens"):
            value = getattr(self, metric_name)
            if value < 0:
                raise ValueError(
                    f"WHAT: {metric_name}={value} es negativo. "
                    f"WHY: los tokens nunca pueden ser negativos. "
                    f"WHERE: UsageRecord.__post_init__"
                )

    def total(self) -> int:
        """Total de tokens de la llamada (input+output+cache_read+cache_write)."""
        return (
            self.input_tokens
            + self.output_tokens
            + self.cache_read_tokens
            + self.cache_write_tokens
        )

    def summary(self) -> str:
        """Resumen legible del registro para logs/diagnostico."""
        return (
            f"agent={self.agent} model={self.model} "
            f"input={self.input_tokens} output={self.output_tokens} "
            f"cache_read={self.cache_read_tokens} cache_write={self.cache_write_tokens} "
            f"total={self.total()} ts={self.timestamp:.1f}"
        )


@dataclass(frozen=True)
class ModelEfficiencyEntry:
    """Eficiencia de un modelo (tokens/llamada) para re-ponderar routing.

    WHAT: Agregado por modelo: llamadas y tokens promedio totales.
    WHY: Frontera (Copilot harness 2026) — el mismo harness varia hasta 40%
    en tokens entre modelos; medir tokens/llamada permite re-ponderar el
    routing por eficiencia y no solo por precio.
    WHERE: ``TokenUsageTracker.model_efficiency_report``.

    Attributes:
        model: Nombre del modelo.
        calls: Numero de llamadas registradas.
        avg_total_tokens: Promedio de tokens totales por llamada.
    """

    model: str
    calls: int
    avg_total_tokens: float


@dataclass(frozen=True)
class CacheHealth:
    """Salud de cache de prompt de un agente.

    WHAT: Diagnostico de hit-ratio (cache_read / (input + cache_read)).
    WHY: Un hit bajo con volumen alto casi siempre es un bug estructural
        (cache-buster: timestamps en system, few-shots reordenados, tool
        list dinamica) y no mala suerte — detectarlo ahorra hasta -70%.
    WHERE: ``TokenUsageTracker.cache_health``.

    Attributes:
        agent: Identificador del agente.
        hit_ratio: Ratio en [0.0, 1.0].
        total_input: Input + cache_read acumulados.
        cache_read: Tokens leidos de cache acumulados.
        needs_attention: True si hay volumen y ratio < minimo.
        reason: Explicacion legible del diagnostico.
    """

    agent: str
    hit_ratio: float
    total_input: int
    cache_read: int
    needs_attention: bool
    reason: str


@dataclass(frozen=True)
class AgentUsageSummary:
    """Agregacion de uso de tokens para un agente.

    WHAT: Vista agregada de todos los registros de un agente.
    WHY: Los dashboards y alertas necesitan una unica estructura por agente
    en lugar de iterar miles de registros crudos.
    WHERE: ``TokenUsageTracker.usage_by_agent`` / ``top_consumers``.

    Attributes:
        agent: Identificador del agente.
        calls: Cantidad de llamadas registradas.
        total_tokens: Suma de tokens (input+output+cache) del agente.
        input_tokens: Suma de tokens de entrada.
        output_tokens: Suma de tokens de salida.
        cache_hits: Cantidad de llamadas con cache_read_tokens > 0.
        est_inferred: True si alguna llamada reporto tokens de cache
            (metricas estimadas/inferidas del provider).
    """

    agent: str
    calls: int
    total_tokens: int
    input_tokens: int
    output_tokens: int
    cache_hits: int
    est_inferred: bool

    def summary(self) -> str:
        """Resumen legible del agregado para logs/diagnostico."""
        return (
            f"agent={self.agent} calls={self.calls} total={self.total_tokens} "
            f"input={self.input_tokens} output={self.output_tokens} "
            f"cache_hits={self.cache_hits} inferred={self.est_inferred}"
        )
