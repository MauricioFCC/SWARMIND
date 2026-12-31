"""routing_mutation_schema.py — Configuracion, constantes y modelos del QD routing.

WHAT: Constantes de topologia/buckets/pesos, logger compartido y dataclasses
inmutables (``RoutingGenome``, ``ScoredGenome``, ``ArchiveDecision``,
``SafetyAllowlist``, ``EvaluationContext``) usadas por la mutacion QD.
WHY: Separar el contrato de datos y configuracion del resto de modulos para
mantener cada archivo por debajo del limite de tamano (SP-18 strangler).
WHERE: Importado por los submodulos ``routing_mutation_*`` y re-exportado por
la fachada ``routing_mutation``.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger("harness.orchestrator.routing_mutation")

# --- Topologias (eje del descriptor) ---------------------------------------
TOPOLOGY_SEQUENTIAL = "sequential"
TOPOLOGY_FANOUT = "fanout"
TOPOLOGY_DEBATE = "debate"
TOPOLOGIES: tuple[str, ...] = (TOPOLOGY_SEQUENTIAL, TOPOLOGY_FANOUT, TOPOLOGY_DEBATE)

# --- Buckets de coste y profundidad (ejes del descriptor) ------------------
COST_LOW = "low"
COST_MID = "mid"
COST_HIGH = "high"
COST_BUCKETS: tuple[str, ...] = (COST_LOW, COST_MID, COST_HIGH)

DEPTH_SHALLOW = "shallow"
DEPTH_DEEP = "deep"
DEPTH_BUCKETS: tuple[str, ...] = (DEPTH_SHALLOW, DEPTH_DEEP)

FAMILY_GENERAL = "general"

#: Umbrales de presupuesto (tokens) para el bucket de coste.
COST_LOW_MAX_TOKENS = 8_000
COST_MID_MAX_TOKENS = 32_000

#: Profundidad de razonamiento inducida por topologia.
TOPOLOGY_DEPTH: dict[str, str] = {
    TOPOLOGY_SEQUENTIAL: DEPTH_SHALLOW,
    TOPOLOGY_FANOUT: DEPTH_SHALLOW,
    TOPOLOGY_DEBATE: DEPTH_DEEP,
}

# --- Temperatura / presupuesto / personas ----------------------------------
TEMPERATURE_MIN = 0.0
TEMPERATURE_MAX = 2.0
TEMPERATURE_SPAN = TEMPERATURE_MAX - TEMPERATURE_MIN
TEMPERATURE_JITTER_STEPS: tuple[float, ...] = (-0.2, -0.1, 0.1, 0.2)

PERSONA_POOL: tuple[str, ...] = (
    "pragmatic_engineer",
    "rigorous_scientist",
    "adversarial_reviewer",
    "creative_explorer",
    "risk_averse_guardian",
    "efficiency_optimizer",
)

BUDGET_MIN_TOKENS = 1
BUDGET_MAX_TOKENS = 200_000
BUDGET_JITTER_FACTOR = 0.25

# --- Mutacion ---------------------------------------------------------------
#: Genes mutados por generacion: siempre >= 1, a veces 2 (rate configurable).
GENES_MIN_PER_MUTATION = 1
GENES_MAX_PER_MUTATION = 2
EXTRA_GENE_MUTATION_RATE = 0.35
REORDER_PROBABILITY = 0.25
_GENE_KINDS: tuple[str, ...] = (
    "skills",
    "agents",
    "temperature",
    "persona",
    "topology",
    "budget_tokens",
)

# --- Fitness compuesto ------------------------------------------------------
DEFAULT_LAMBDA_COST = 0.5
DEFAULT_MU_LATENCY = 0.1
DEFAULT_NU_NOVELTY = 0.3

# --- Distancia semantica (Jaccard + estructura) ----------------------------
DISTANCE_WEIGHT_SKILLS = 0.35
DISTANCE_WEIGHT_AGENTS = 0.35
DISTANCE_WEIGHT_TEMPERATURE = 0.10
DISTANCE_WEIGHT_PERSONA = 0.10
DISTANCE_WEIGHT_TOPOLOGY = 0.10

#: Marcadores de acciones irreversibles o exposicion de secretos (SEG/SBX).
FORBIDDEN_MARKERS: tuple[str, ...] = (
    "rm -rf",
    "drop table",
    "truncate table",
    "delete_all",
    "force push",
    "force-push",
    "--no-verify",
    "secret",
    "api_key",
    "apikey",
    "password",
    "private_key",
    "credential",
    "exfiltrat",
    "disable_safety",
    "disable-safety",
)

SAFE_REASON = "OK: genoma seguro (allowlist + reversible, sin secretos)"
EQUIVALENT_REASON = (
    "DESCARTADA: variante equivalente; no mejora el baseline, no cubre un "
    "nicho nuevo ni expone un fallo (analogia mutation testing)."
)
ARCHIVED_REASON = "ARCHIVADA: variante sana (nueva, mejor o senal de fallo)."

_AGENTS_DIR = Path(__file__).resolve().parents[2] / ".opencode" / "agents"


@dataclass(frozen=True)
class RoutingGenome:
    """Genoma de routing inmutable (genes mutables por ``mutate``).

    Attributes:
        skills: Skill por paso del plan.
        agents: Agente por paso (paralelo a ``skills``).
        temperature: Creatividad del modelo (``TEMPERATURE_MIN..MAX``).
        persona: Anclaje anti-hivemind.
        topology: ``sequential``, ``fanout`` o ``debate``.
        budget_tokens: Presupuesto de tokens (> 0).
    """

    skills: tuple[str, ...]
    agents: tuple[str, ...]
    temperature: float
    persona: str
    topology: str
    budget_tokens: int

    def __post_init__(self) -> None:
        """Valida invariantes del genoma (WHAT+WHY+WHERE si fallan)."""
        if self.topology not in TOPOLOGIES:
            raise ValueError(
                f"WHAT: topologia invalida {self.topology!r}. "
                f"WHY: solo se admiten {list(TOPOLOGIES)}. "
                "WHERE: RoutingGenome.__post_init__"
            )
        if not TEMPERATURE_MIN <= self.temperature <= TEMPERATURE_MAX:
            raise ValueError(
                f"WHAT: temperature fuera de rango {self.temperature!r}. "
                f"WHY: rango valido [{TEMPERATURE_MIN}, {TEMPERATURE_MAX}]. "
                "WHERE: RoutingGenome.__post_init__"
            )
        if self.budget_tokens <= 0:
            raise ValueError(
                f"WHAT: budget_tokens no positivo {self.budget_tokens!r}. "
                "WHY: el presupuesto debe ser > 0 para acotar el coste. "
                "WHERE: RoutingGenome.__post_init__"
            )


@dataclass(frozen=True)
class ScoredGenome:
    """Genoma evaluado y ubicado en un nicho del archivo QD.

    Attributes:
        genome: Genoma evaluado.
        fitness: Fitness compuesto (calidad - coste - latencia + novedad).
        descriptor: Clave de nicho (ejes discretizados).
        novelty: Distancia semantica media al resto del archivo.
    """

    genome: RoutingGenome
    fitness: float
    descriptor: str
    novelty: float


@dataclass(frozen=True)
class ArchiveDecision:
    """Resultado de evaluar una variante contra el archivo QD.

    Attributes:
        accepted: True si la variante se archivo.
        reason: Motivo legible (que se hizo y por que).
        scored: Variante puntuada (None si la rechazo el gate de seguridad).
    """

    accepted: bool
    reason: str
    scored: ScoredGenome | None


@dataclass(frozen=True)
class SafetyAllowlist:
    """Allowlist de seguridad para variantes de routing (SEG/SBX).

    Attributes:
        skills: Skills permitidas.
        agents: Agentes permitidos.
        forbidden_markers: Tokens de acciones irreversibles/secretos.
    """

    skills: frozenset[str]
    agents: frozenset[str]
    forbidden_markers: frozenset[str] = field(
        default_factory=lambda: frozenset(FORBIDDEN_MARKERS)
    )


@dataclass(frozen=True)
class EvaluationContext:
    """Parametros de evaluacion de una variante (SDD: input explicito).

    Attributes:
        allowlist: Gate de seguridad (skills/agentes/marcadores).
        cost_bucket: Bucket de coste del nicho.
        depth_bucket: Bucket de profundidad del nicho.
        baseline_fitness: Fitness del champion actual.
        baseline_failures: Fallos conocidos del baseline.
        observed_failures: Fallos observados en la variante (senal).
        lambda_cost: Peso de la penalizacion de coste.
        mu_latency: Peso de la penalizacion de latencia.
        nu_novelty: Peso del bonus de novedad.
    """

    allowlist: SafetyAllowlist
    cost_bucket: str
    depth_bucket: str
    baseline_fitness: float
    baseline_failures: tuple[str, ...] = ()
    observed_failures: tuple[str, ...] = ()
    lambda_cost: float = DEFAULT_LAMBDA_COST
    mu_latency: float = DEFAULT_MU_LATENCY
    nu_novelty: float = DEFAULT_NU_NOVELTY
