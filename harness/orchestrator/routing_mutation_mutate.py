"""routing_mutation_mutate.py — Mutacion determinista de 1-2 genes del genoma.

WHAT: Seleccion de genes (skills, agentes, temperatura, persona, topologia,
presupuesto), sustitucion por vecinos semanticos, jitter acotado, reordenado
y garantia de al menos un cambio con el ``rng`` inyectado.
WHY: Explorar vecinos del routing de forma reproducible sin caer por debajo
del baseline (Lehman & Stanley 2011; Heuresis 2026).
WHERE: Usado por ``coordinator_dispatch`` y re-exportado por la fachada
``routing_mutation``.
"""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import replace

from harness.orchestrator.routing_mutation_schema import (
    _GENE_KINDS,
    BUDGET_JITTER_FACTOR,
    BUDGET_MAX_TOKENS,
    BUDGET_MIN_TOKENS,
    EXTRA_GENE_MUTATION_RATE,
    GENES_MAX_PER_MUTATION,
    GENES_MIN_PER_MUTATION,
    PERSONA_POOL,
    REORDER_PROBABILITY,
    TEMPERATURE_JITTER_STEPS,
    TEMPERATURE_MAX,
    TEMPERATURE_MIN,
    TOPOLOGIES,
    RoutingGenome,
)


def _mutation_count(rng: random.Random) -> int:
    """Decide cuantos genes mutar (1 o 2) segun la rate configurable.

    Args:
        rng: Generador aleatorio inyectado.

    Returns:
        ``GENES_MIN_PER_MUTATION`` o ``GENES_MAX_PER_MUTATION``.
    """
    if rng.random() < EXTRA_GENE_MUTATION_RATE:
        return GENES_MAX_PER_MUTATION
    return GENES_MIN_PER_MUTATION


def _pick_neighbor(value: str, candidates: Sequence[str], rng: random.Random) -> str:
    """Elige un vecino semantico distinto del valor actual.

    Args:
        value: Valor actual.
        candidates: Vecinos candidatos.
        rng: Generador aleatorio inyectado.

    Returns:
        Vecino distinto, o el valor original si no hay alternativa.
    """
    options = tuple(candidate for candidate in candidates if candidate != value)
    return rng.choice(options) if options else value


def _reorder_if_needed(
    values: tuple[str, ...], rng: random.Random
) -> tuple[str, ...]:
    """Reordena aleatoriamente la secuencia con probabilidad configurable.

    Args:
        values: Secuencia de genes (skills o agentes).
        rng: Generador aleatorio inyectado.

    Returns:
        Secuencia posiblemente reordenada.
    """
    if len(values) < 2 or rng.random() >= REORDER_PROBABILITY:
        return values
    shuffled = list(values)
    rng.shuffle(shuffled)
    return tuple(shuffled)


def _mutate_sequence(
    values: tuple[str, ...],
    *,
    neighbors: Mapping[str, Sequence[str]],
    rng: random.Random,
) -> tuple[str, ...]:
    """Muta una secuencia: sustituye un gen por vecino y reordena.

    Args:
        values: Secuencia de genes.
        neighbors: Mapa valor -> vecinos semanticos.
        rng: Generador aleatorio inyectado.

    Returns:
        Secuencia mutada (o la misma si no hay genes).
    """
    if not values:
        return values
    index = rng.randrange(len(values))
    candidates = neighbors.get(values[index], ())
    mutated = list(values)
    mutated[index] = _pick_neighbor(values[index], candidates, rng)
    return _reorder_if_needed(tuple(mutated), rng)


def _jitter_temperature(current: float, rng: random.Random) -> float:
    """Aplica jitter de temperatura garantizando un cambio dentro de rango.

    Args:
        current: Temperatura actual.
        rng: Generador aleatorio inyectado.

    Returns:
        Temperatura distinta dentro de ``[TEMPERATURE_MIN, TEMPERATURE_MAX]``.
    """
    steps = list(TEMPERATURE_JITTER_STEPS)
    rng.shuffle(steps)
    for delta in steps:
        candidate = round(current + delta, 4)
        candidate = min(TEMPERATURE_MAX, max(TEMPERATURE_MIN, candidate))
        if candidate != current:
            return candidate
    return current


def _jitter_budget(current: int, rng: random.Random) -> int:
    """Aplica jitter multiplicativo al presupuesto de tokens.

    Args:
        current: Presupuesto actual.
        rng: Generador aleatorio inyectado.

    Returns:
        Presupuesto distinto y acotado a ``[BUDGET_MIN_TOKENS, BUDGET_MAX_TOKENS]``.
    """
    delta = rng.uniform(-BUDGET_JITTER_FACTOR, BUDGET_JITTER_FACTOR)
    candidate = int(current * (1.0 + delta))
    candidate = min(BUDGET_MAX_TOKENS, max(BUDGET_MIN_TOKENS, candidate))
    if candidate == current:
        candidate = current + 1 if current < BUDGET_MAX_TOKENS else current - 1
    return candidate


def _mutate_persona(current: str, rng: random.Random) -> str:
    """Sustituye la persona por otra del pool anti-hivemind.

    Args:
        current: Persona actual.
        rng: Generador aleatorio inyectado.

    Returns:
        Persona distinta, o la original si el pool no tiene alternativas.
    """
    options = tuple(persona for persona in PERSONA_POOL if persona != current)
    return rng.choice(options) if options else current


def _mutate_topology(current: str, rng: random.Random) -> str:
    """Sustituye la topologia por otra valida distinta.

    Args:
        current: Topologia actual.
        rng: Generador aleatorio inyectado.

    Returns:
        Topologia distinta.
    """
    options = tuple(topology for topology in TOPOLOGIES if topology != current)
    return rng.choice(options) if options else current


def _apply_gene_mutation(
    genome: RoutingGenome,
    kind: str,
    *,
    neighbors: Mapping[str, Sequence[str]],
    rng: random.Random,
) -> RoutingGenome:
    """Aplica la mutacion de un unico gen (tipo de campo) del genoma.

    Args:
        genome: Genoma de partida.
        kind: Campo a mutar (``_GENE_KINDS``).
        neighbors: Mapa valor -> vecinos semanticos.
        rng: Generador aleatorio inyectado.

    Returns:
        Genoma con el gen indicado mutado.
    """
    if kind == "skills":
        return replace(genome, skills=_mutate_sequence(
            genome.skills, neighbors=neighbors, rng=rng
        ))
    if kind == "agents":
        return replace(genome, agents=_mutate_sequence(
            genome.agents, neighbors=neighbors, rng=rng
        ))
    if kind == "temperature":
        return replace(genome, temperature=_jitter_temperature(genome.temperature, rng))
    if kind == "persona":
        return replace(genome, persona=_mutate_persona(genome.persona, rng))
    if kind == "topology":
        return replace(genome, topology=_mutate_topology(genome.topology, rng))
    return replace(genome, budget_tokens=_jitter_budget(genome.budget_tokens, rng))


def mutate(
    genome: RoutingGenome,
    *,
    neighbors: Mapping[str, Sequence[str]],
    rng: random.Random,
) -> RoutingGenome:
    """Muta 1-2 genes del genoma de forma determinista con ``rng``.

    Sustituye genes por vecinos semanticos, aplica jitter de temperatura y
    presupuesto, cambia persona/topologia y reordena secuencias. Garantiza al
    menos un cambio.

    Args:
        genome: Genoma baseline (champion).
        neighbors: Mapa valor -> vecinos semanticos.
        rng: Generador aleatorio inyectado (determinismo con seed).

    Returns:
        Genoma mutado (distinto del original).
    """
    count = _mutation_count(rng)
    kinds = rng.sample(_GENE_KINDS, k=count)
    mutated = genome
    for kind in kinds:
        mutated = _apply_gene_mutation(
            mutated, kind, neighbors=neighbors, rng=rng
        )
    if mutated == genome:
        mutated = _apply_gene_mutation(
            genome, "temperature", neighbors=neighbors, rng=rng
        )
    return mutated
