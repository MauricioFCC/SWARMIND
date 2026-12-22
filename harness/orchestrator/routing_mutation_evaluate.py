"""routing_mutation_evaluate.py — Fitness compuesto y archivo de variantes.

WHAT: Calcula el fitness calidad - coste - latencia + novedad, decide si una
variante aporta (nicho nuevo, mejora o senal de fallo) y la archiva tras
pasar el gate de seguridad.
WHY: Cierra el ciclo del QD routing manteniendo evidencia medible y descarte
explicito de variantes equivalentes (GATE/ADV).
WHERE: Usado por ``coordinator_dispatch`` y re-exportado por la fachada
``routing_mutation``.
"""

from __future__ import annotations

from harness.orchestrator.routing_mutation_archive import QDArchive
from harness.orchestrator.routing_mutation_descriptor import behavior_descriptor
from harness.orchestrator.routing_mutation_safety import is_safe
from harness.orchestrator.routing_mutation_schema import (
    ARCHIVED_REASON,
    EQUIVALENT_REASON,
    ArchiveDecision,
    EvaluationContext,
    RoutingGenome,
    ScoredGenome,
    logger,
)


def _composite_fitness(
    quality: float,
    cost: float,
    latency: float,
    novelty: float,
    context: EvaluationContext,
) -> float:
    """Fitness compuesto: calidad - lambda*coste - mu*latencia + nu*novelty.

    Args:
        quality: Calidad observada (gates T1/T2).
        cost: Coste normalizado.
        latency: Latencia normalizada.
        novelty: Bonus de novedad.
        context: Pesos del fitness.

    Returns:
        Fitness compuesto (mayor es mejor).
    Raises:
        ValueError: Si cost o latency son negativos (WHAT+WHY+WHERE).
    """
    if cost < 0.0 or latency < 0.0:
        raise ValueError(
            f"WHAT: cost/latency negativos (cost={cost}, latency={latency}). "
            "WHY: solo se penaliza coste/latencia no negativos. "
            "WHERE: routing_mutation._composite_fitness"
        )
    return (
        quality
        - context.lambda_cost * cost
        - context.mu_latency * latency
        + context.nu_novelty * novelty
    )


def _is_healthy_variant(
    archive: QDArchive,
    scored: ScoredGenome,
    context: EvaluationContext,
) -> bool:
    """Decide si la variante aporta (nicho nuevo, mejora o senal de fallo).

    Args:
        archive: Archivo QD actual.
        scored: Variante puntuada.
        context: Baseline y fallos de referencia.

    Returns:
        True si debe archivarse; False si es equivalente (descartable).
    """
    existing = archive.best_per_niche().get(scored.descriptor)
    if existing is None:
        return True
    if scored.fitness > existing.fitness:
        return True
    if scored.fitness > context.baseline_fitness:
        return True
    return any(
        failure not in context.baseline_failures
        for failure in context.observed_failures
    )


def evaluate_and_archive(
    genome: RoutingGenome,
    archive: QDArchive,
    *,
    quality: float,
    cost: float,
    latency: float,
    context: EvaluationContext,
) -> ArchiveDecision:
    """Evalua la variante y la archiva si es sana, nueva o mejora el baseline.

    Args:
        genome: Variante de routing; archive: archivo QD destino.
        quality: Calidad T1/T2; cost: coste; latency: latencia (>=0).
        context: Allowlist, buckets, baseline, fallos y pesos.

    Returns:
        ArchiveDecision (aceptada o motivo de descarte).
    """
    safe, reason = is_safe(genome, allowlist=context.allowlist)
    if not safe:
        logger.warning("routing_mutation: rechazada por seguridad (%s)", reason)
        return ArchiveDecision(accepted=False, reason=reason, scored=None)
    descriptor = behavior_descriptor(
        genome, cost_bucket=context.cost_bucket, depth_bucket=context.depth_bucket
    )
    novelty = archive.novelty(genome)
    fitness = _composite_fitness(quality, cost, latency, novelty, context)
    scored = ScoredGenome(genome, fitness, descriptor, novelty)
    if not _is_healthy_variant(archive, scored, context):
        return ArchiveDecision(accepted=False, reason=EQUIVALENT_REASON, scored=scored)
    archive.add(scored)
    return ArchiveDecision(accepted=True, reason=ARCHIVED_REASON, scored=scored)
