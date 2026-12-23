"""routing_mutation_descriptor.py — Distancia semantica y descriptor de nicho.

WHAT: Similitud de Jaccard, distancia ponderada entre genomas, buckets de
coste/profundidad y construccion de la clave de nicho por familia y topologia.
WHY: El descriptor comportamental es un contrato compartido por archivo,
mutacion y evaluacion; aislarlo evita duplicar ejes y facilita pruebas.
WHERE: Importado por ``routing_mutation_safety``, ``routing_mutation_archive``
y ``routing_mutation_evaluate``; re-exportado por la fachada.
"""

from __future__ import annotations

from collections.abc import Sequence

from harness.orchestrator.routing_mutation_schema import (
    COST_BUCKETS,
    COST_HIGH,
    COST_LOW,
    COST_LOW_MAX_TOKENS,
    COST_MID,
    COST_MID_MAX_TOKENS,
    DEPTH_BUCKETS,
    DEPTH_SHALLOW,
    DISTANCE_WEIGHT_AGENTS,
    DISTANCE_WEIGHT_PERSONA,
    DISTANCE_WEIGHT_SKILLS,
    DISTANCE_WEIGHT_TEMPERATURE,
    DISTANCE_WEIGHT_TOPOLOGY,
    FAMILY_GENERAL,
    TEMPERATURE_SPAN,
    TOPOLOGY_DEPTH,
    RoutingGenome,
)
from harness.orchestrator.skill_bundler import DOMAIN_SKILLS


def _build_skill_domains() -> dict[str, str]:
    """Invierte ``DOMAIN_SKILLS`` a skill -> dominio (familia dominante).

    Returns:
        Mapa skill -> primer dominio que la contiene (determinista).
    """
    mapping: dict[str, str] = {}
    for domain, skills in DOMAIN_SKILLS.items():
        for skill in skills:
            mapping.setdefault(skill, domain)
    return mapping


_SKILL_DOMAIN: dict[str, str] = _build_skill_domains()


def _jaccard(left: Sequence[str], right: Sequence[str]) -> float:
    """Similitud de Jaccard entre dos secuencias (0.0 = disjuntas).

    Args:
        left: Primera secuencia.
        right: Segunda secuencia.

    Returns:
        Interseccion / union; 1.0 si ambas estan vacias (identicas).
    """
    set_left, set_right = set(left), set(right)
    union = set_left | set_right
    if not union:
        return 1.0
    return len(set_left & set_right) / len(union)


def genome_distance(left: RoutingGenome, right: RoutingGenome) -> float:
    """Distancia semantica ponderada entre dos genomas (0.0 = identicos).

    Combina Jaccard de skills y agentes con diferencias normalizadas de
    temperatura, persona y topologia.

    Args:
        left: Primer genoma.
        right: Segundo genoma.

    Returns:
        Distancia en [0.0, 1.0].
    """
    skill_d = 1.0 - _jaccard(left.skills, right.skills)
    agent_d = 1.0 - _jaccard(left.agents, right.agents)
    temp_d = min(1.0, abs(left.temperature - right.temperature) / TEMPERATURE_SPAN)
    persona_d = 0.0 if left.persona == right.persona else 1.0
    topology_d = 0.0 if left.topology == right.topology else 1.0
    return (
        DISTANCE_WEIGHT_SKILLS * skill_d
        + DISTANCE_WEIGHT_AGENTS * agent_d
        + DISTANCE_WEIGHT_TEMPERATURE * temp_d
        + DISTANCE_WEIGHT_PERSONA * persona_d
        + DISTANCE_WEIGHT_TOPOLOGY * topology_d
    )


def cost_bucket_for(budget_tokens: int) -> str:
    """Discretiza el presupuesto de tokens en un bucket de coste.

    Args:
        budget_tokens: Presupuesto de tokens (> 0).

    Returns:
        ``low``, ``mid`` o ``high``.
    """
    if budget_tokens <= COST_LOW_MAX_TOKENS:
        return COST_LOW
    if budget_tokens <= COST_MID_MAX_TOKENS:
        return COST_MID
    return COST_HIGH


def depth_bucket_for(topology: str) -> str:
    """Deriva el bucket de profundidad a partir de la topologia.

    Args:
        topology: Topologia del genoma.

    Returns:
        ``shallow`` o ``deep`` (shallow por defecto si es desconocida).
    """
    return TOPOLOGY_DEPTH.get(topology, DEPTH_SHALLOW)


def _dominant_skill_family(genome: RoutingGenome) -> str:
    """Devuelve la familia (dominio) de la skill dominante del genoma.

    Args:
        genome: Genoma consultado.

    Returns:
        Dominio de la primera skill, o ``general`` si no hay/desconoce.
    """
    if not genome.skills:
        return FAMILY_GENERAL
    return _SKILL_DOMAIN.get(genome.skills[0], FAMILY_GENERAL)


def behavior_descriptor(
    genome: RoutingGenome,
    *,
    cost_bucket: str,
    depth_bucket: str,
) -> str:
    """Construye la clave de nicho con 4 ejes discretizados y estables.

    Raises:
        ValueError: Si los buckets no pertenecen a sus dominios.
    """
    _validate_buckets(cost_bucket, depth_bucket)
    family = _dominant_skill_family(genome)
    return f"cost={cost_bucket}|depth={depth_bucket}|family={family}|topology={genome.topology}"


def _validate_buckets(cost_bucket: str, depth_bucket: str) -> None:
    """Valida que los buckets de coste y profundidad sean admitidos.

    Args:
        cost_bucket: Bucket de coste a validar.
        depth_bucket: Bucket de profundidad a validar.

    Raises:
        ValueError: Si algun bucket no pertenece a su dominio (WHAT+WHY+WHERE).
    """
    if cost_bucket not in COST_BUCKETS:
        raise ValueError(
            f"WHAT: cost_bucket invalido {cost_bucket!r}. "
            f"WHY: valores admitidos {list(COST_BUCKETS)}. "
            "WHERE: routing_mutation.behavior_descriptor"
        )
    if depth_bucket not in DEPTH_BUCKETS:
        raise ValueError(
            f"WHAT: depth_bucket invalido {depth_bucket!r}. "
            f"WHY: valores admitidos {list(DEPTH_BUCKETS)}. "
            "WHERE: routing_mutation.behavior_descriptor"
        )
