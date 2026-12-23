"""Constantes, enums, keywords y escala de ``difficulty_router``.

WHAT: umbrales, ``ComplexityLevel``, ``PipelineType``, fan-out y keywords de dominio.
WHY: separar datos/decision de escala de la fachada SP-18 sin cambiar conducta.
WHERE: importado por ``difficulty_router``.
"""

from __future__ import annotations

import logging
import os
from enum import Enum

logger = logging.getLogger("harness.orchestrator.difficulty_router")

# Umbrales de score (exclusivos) que separan los niveles de complejidad.
TRIVIAL_SCORE_MAX = 0.1
SIMPLE_SCORE_MAX = 0.25
MODERATE_SCORE_MAX = 0.45
COMPLEX_SCORE_MAX = 0.7

# Umbrales de longitud del mensaje (chars, exclusivos) que graduan la
# contribucion de tamano al score (MAG: sin literales en las comparaciones).
SHORT_TEXT_THRESHOLD_CHARS = 200
MEDIUM_TEXT_THRESHOLD_CHARS = 500
LONG_TEXT_THRESHOLD_CHARS = 1000


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class ComplexityLevel(str, Enum):
    """Nivel de complejidad de una tarea."""
    TRIVIAL = "trivial"        # 1 step, 1 agent, respuesta directa
    SIMPLE = "simple"          # 1-2 subtasks, 1-2 agents
    MODERATE = "moderate"      # 2-3 subtasks, 2-3 agents, 1-2 niveles
    COMPLEX = "complex"        # 3-5 subtasks, 3+ agents, 2-3 niveles
    VERY_COMPLEX = "very_complex"  # 5+ subtasks, 4+ agents, 3+ niveles


class PipelineType(str, Enum):
    """Tipo de pipeline a ejecutar."""
    SHALLOW = "shallow"     # Directo: detect agent → execute → return
    STANDARD = "standard"   # Plan → execute 1-2 levels → return
    DEEP = "deep"           # Plan → execute multi-level → iterate → consolidate

#: Fan-out maximo por defecto (agentes concurrentes) — cap de seguridad.
MAX_FANOUT_DEFAULT = 5
#: Escalado XLarge historico (3-11), tras override explicito del operador.
MAX_FANOUT_XLARGE = 11
#: Env que sobreescribe el cap de fan-out (entero >= 1).
ENV_MAX_FANOUT = "SWARMIND_MAX_FANOUT"

#: Agentes deseados por nivel de complejidad (antes de aplicar el cap).
_COMPLEXITY_TO_AGENTS: dict[ComplexityLevel, int] = {
    ComplexityLevel.TRIVIAL: 1,
    ComplexityLevel.SIMPLE: 2,
    ComplexityLevel.MODERATE: 3,
    ComplexityLevel.COMPLEX: 5,
    ComplexityLevel.VERY_COMPLEX: MAX_FANOUT_XLARGE,
}


def resolve_max_fanout(default: int = MAX_FANOUT_DEFAULT) -> int:
    """Resuelve el cap de fan-out desde ``SWARMIND_MAX_FANOUT`` o el default.

    Args:
        default: Valor a usar si la env no existe, no es entero o es ``< 1``.

    Returns:
        Entero ``>= 1``. Nunca lanza: ante env invalido retorna ``default``.
    """
    raw = os.getenv(ENV_MAX_FANOUT, "")
    if not raw or not raw.strip():
        return default
    try:
        value = int(raw.strip())
    except (TypeError, ValueError) as exc:
        _warn_invalid_fanout(raw, exc)
        return default
    if value < 1:
        _warn_nonpositive_fanout(value)
        return default
    return value


def _warn_invalid_fanout(raw: str, exc: Exception) -> None:
    """Registra warning cuando el fan-out de entorno no es entero."""
    logger.warning(
        "difficulty_router: WHAT: %s='%s' invalido: %s. "
        "WHY: debe ser un entero >= 1. WHERE: resolve_max_fanout",
        ENV_MAX_FANOUT,
        raw,
        exc,
    )


def _warn_nonpositive_fanout(value: int) -> None:
    """Registra warning cuando el fan-out de entorno es menor que 1."""
    logger.warning(
        "difficulty_router: WHAT: %s=%d < 1. "
        "WHY: un fan-out no puede ser cero/negativo. WHERE: resolve_max_fanout",
        ENV_MAX_FANOUT,
        value,
    )


class ScaleDecider:
    """Decide el tamano del swarm (fan-out) capado por ``MAX_FANOUT_DEFAULT``.

    Traduce ``ComplexityLevel`` a un numero de agentes deseados (1..11) y lo
    limita al cap efectivo (env ``SWARMIND_MAX_FANOUT`` o 5). Nunca devuelve
    mas agentes que el cap.

    Uso:
        ScaleDecider().decide(ComplexityLevel.VERY_COMPLEX)  # -> 5 (cap default)
    """

    def __init__(self, max_fanout: int | None = None) -> None:
        """Inicializa el decider.

        Args:
            max_fanout: Cap explicito; si es ``None`` usa
                :func:`resolve_max_fanout` (env ``SWARMIND_MAX_FANOUT`` o
                ``MAX_FANOUT_DEFAULT``).
        """
        self._max_fanout = (
            max_fanout if max_fanout is not None else resolve_max_fanout()
        )

    @property
    def max_fanout(self) -> int:
        """Cap efectivo de agentes concurrentes."""
        return self._max_fanout

    def decide(self, complexity: ComplexityLevel) -> int:
        """Numero de agentes para ``complexity``, nunca mayor que el cap.

        Args:
            complexity: Nivel de complejidad clasificado por ``DifficultyRouter``.

        Returns:
            Entero en ``[1, max_fanout]`` = ``min(agentes_deseados, cap)``.
        """
        desired = _COMPLEXITY_TO_AGENTS.get(complexity, MAX_FANOUT_XLARGE)
        return min(desired, self._max_fanout)

# Palabras que indican alta complejidad
HIGH_COMPLEXITY_KEYWORDS = {
    "arquitectura", "architecture", "diseñar", "design",
    "investigar", "research", "analizar", "analyze",
    "optimizar", "optimize", "migrar", "migrate",
    "integrar", "integrate", "refactorizar", "refactor",
    "arquitectónico", "infraestructura", "infrastructure",
    "escalar", "scale", "distribuido", "distributed",
    "microservicio", "microservices", "event driven",
    "dominio", "domain", "ddd", "hexagonal", "clean architecture",
}

# Palabras que indican tarea simple
LOW_COMPLEXITY_KEYWORDS = {
    "hola", "hello", "hi",
    "test", "prueba",
}

# Verbos técnicos que indican acción compleja
TECH_VERBS = {
    "implementar", "implement", "desarrollar", "develop",
    "construir", "build", "crear", "create",
    "desplegar", "deploy", "configurar", "configure",
    "automatizar", "automate", "orquestar", "orchestrate",
}

# Patrones de ambigüedad (tarea mal definida = más compleja)
AMBIGUITY_PATTERNS = [
    r'\b(etc|etcétera)\b',
    r'\.\.\.',
    r'\by\s+otras\b',
    r'\band\s+more\b',
    r'\bentre\s+otras\b',
    r'\bcomo\s+sea\b',
    r'\bwhatever\b',
]

# Dominios detectables
DOMAIN_KEYWORDS = {
    "backend": {"api", "rest", "endpoint", "servicio", "service", "server", "database", "db", "sql", "nosql"},
    "frontend": {"ui", "ux", "frontend", "react", "vue", "angular", "diseño", "componente", "página", "web"},
    "mobile": {"mobile", "android", "ios", "app", "kotlin", "swift", "flutter", "react native"},
    "devops": {"devops", "docker", "kubernetes", "ci/cd", "deploy", "infra", "terraform", "ansible"},
    "data": {"data", "ml", "ai", "modelo", "train", "entrenar", "dataset", "pipeline", "analytics"},
    "security": {"security", "seguridad", "auth", "oauth", "jwt", "hipaa", "pci", "encrypt"},
    "trading": {"trading", "quant", "estrategia", "strategy", "broker", "market", "alpha", "portfolio"},
    "healthtech": {"health", "healthcare", "clinical", "patient", "fhir", "hl7", "hipaa", "ehr"},
    "retail": {"pos", "retail", "ecommerce", "inventory", "stock", "invoice", "checkout", "payment"},
}
