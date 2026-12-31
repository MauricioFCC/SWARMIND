"""routing_mutation.py — Mutacion sana de routing con Quality-Diversity (QD).

WHAT: Genoma de routing (skills, agentes, temperatura, persona, topologia,
presupuesto), descriptor de comportamiento discretizado, archivo QD
MAP-Elites/CVT que conserva la mejor variante por nicho, novedad por distancia
semantica, mutacion de 1-2 genes hacia vecinos semanticos, gate de seguridad
(allowlist + reversibilidad) y fitness compuesto calidad - coste - latencia +
novedad.
WHY: Frontera 2026 — los MAS sufren Diversity Collapse (ACL Findings 2026);
explorar vecinos del routing descubre variantes nuevas sin caer por debajo del
baseline (Mouret & Clune 2015; Lehman & Stanley 2011; Heuresis 2026).
WHERE: Delante de ``agent_selector``/``skill_bundler``; produce variantes
candidatas a canary/shadow con rollback (SBX/GATE/ADV).

Fachada strangler (SP-18): la implementacion vive en los submodulos
``routing_mutation_schema`` (constantes/modelos), ``routing_mutation_descriptor``
(distancia/descriptor), ``routing_mutation_archive`` (QDArchive),
``routing_mutation_safety`` (allowlist/gate), ``routing_mutation_mutate``
(mutacion) y ``routing_mutation_evaluate`` (fitness/archivo). Este modulo
re-exporta todos los simbolos historicos para preservar la API publica.

Uso:
    allow = default_allowlist()
    archive = QDArchive()
    ctx = EvaluationContext(
        allowlist=allow, cost_bucket=cost_bucket_for(4000),
        depth_bucket=depth_bucket_for("sequential"), baseline_fitness=0.5,
    )
    mutant = mutate(genome, neighbors=build_semantic_neighbors(), rng=random.Random(7))
    decision = evaluate_and_archive(mutant, archive, quality=0.8, cost=0.1,
                                    latency=0.2, context=ctx)
"""

from __future__ import annotations

import logging
import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path

from harness.orchestrator.agent_selector import AGENT_KEYWORDS
from harness.orchestrator.routing_mutation_archive import QDArchive
from harness.orchestrator.routing_mutation_descriptor import (
    _SKILL_DOMAIN,
    _build_skill_domains,
    _dominant_skill_family,
    _jaccard,
    behavior_descriptor,
    cost_bucket_for,
    depth_bucket_for,
    genome_distance,
)
from harness.orchestrator.routing_mutation_evaluate import (
    _composite_fitness,
    _is_healthy_variant,
    evaluate_and_archive,
)
from harness.orchestrator.routing_mutation_mutate import (
    _apply_gene_mutation,
    _jitter_budget,
    _jitter_temperature,
    _mutate_persona,
    _mutate_sequence,
    _mutate_topology,
    _mutation_count,
    _pick_neighbor,
    _reorder_if_needed,
    mutate,
)
from harness.orchestrator.routing_mutation_safety import (
    _first_allowlist_violation,
    _first_forbidden_marker,
    _load_agent_names,
    build_semantic_neighbors,
    default_allowlist,
    is_safe,
)
from harness.orchestrator.routing_mutation_schema import (
    _AGENTS_DIR,
    _GENE_KINDS,
    ARCHIVED_REASON,
    BUDGET_JITTER_FACTOR,
    BUDGET_MAX_TOKENS,
    BUDGET_MIN_TOKENS,
    COST_BUCKETS,
    COST_HIGH,
    COST_LOW,
    COST_LOW_MAX_TOKENS,
    COST_MID,
    COST_MID_MAX_TOKENS,
    DEFAULT_LAMBDA_COST,
    DEFAULT_MU_LATENCY,
    DEFAULT_NU_NOVELTY,
    DEPTH_BUCKETS,
    DEPTH_DEEP,
    DEPTH_SHALLOW,
    DISTANCE_WEIGHT_AGENTS,
    DISTANCE_WEIGHT_PERSONA,
    DISTANCE_WEIGHT_SKILLS,
    DISTANCE_WEIGHT_TEMPERATURE,
    DISTANCE_WEIGHT_TOPOLOGY,
    EQUIVALENT_REASON,
    EXTRA_GENE_MUTATION_RATE,
    FAMILY_GENERAL,
    FORBIDDEN_MARKERS,
    GENES_MAX_PER_MUTATION,
    GENES_MIN_PER_MUTATION,
    PERSONA_POOL,
    REORDER_PROBABILITY,
    SAFE_REASON,
    TEMPERATURE_JITTER_STEPS,
    TEMPERATURE_MAX,
    TEMPERATURE_MIN,
    TEMPERATURE_SPAN,
    TOPOLOGIES,
    TOPOLOGY_DEBATE,
    TOPOLOGY_DEPTH,
    TOPOLOGY_FANOUT,
    TOPOLOGY_SEQUENTIAL,
    ArchiveDecision,
    EvaluationContext,
    RoutingGenome,
    SafetyAllowlist,
    ScoredGenome,
    logger,
)
from harness.orchestrator.skill_bundler import DOMAIN_SKILLS, SKILL_TO_AGENT

__all__ = [
    "AGENT_KEYWORDS",
    "ARCHIVED_REASON",
    "BUDGET_JITTER_FACTOR",
    "BUDGET_MAX_TOKENS",
    "BUDGET_MIN_TOKENS",
    "COST_BUCKETS",
    "COST_HIGH",
    "COST_LOW",
    "COST_LOW_MAX_TOKENS",
    "COST_MID",
    "COST_MID_MAX_TOKENS",
    "DEFAULT_LAMBDA_COST",
    "DEFAULT_MU_LATENCY",
    "DEFAULT_NU_NOVELTY",
    "DEPTH_BUCKETS",
    "DEPTH_DEEP",
    "DEPTH_SHALLOW",
    "DISTANCE_WEIGHT_AGENTS",
    "DISTANCE_WEIGHT_PERSONA",
    "DISTANCE_WEIGHT_SKILLS",
    "DISTANCE_WEIGHT_TEMPERATURE",
    "DISTANCE_WEIGHT_TOPOLOGY",
    "DOMAIN_SKILLS",
    "EQUIVALENT_REASON",
    "EXTRA_GENE_MUTATION_RATE",
    "FAMILY_GENERAL",
    "FORBIDDEN_MARKERS",
    "GENES_MAX_PER_MUTATION",
    "GENES_MIN_PER_MUTATION",
    "PERSONA_POOL",
    "REORDER_PROBABILITY",
    "SAFE_REASON",
    "SKILL_TO_AGENT",
    "TEMPERATURE_JITTER_STEPS",
    "TEMPERATURE_MAX",
    "TEMPERATURE_MIN",
    "TEMPERATURE_SPAN",
    "TOPOLOGIES",
    "TOPOLOGY_DEBATE",
    "TOPOLOGY_DEPTH",
    "TOPOLOGY_FANOUT",
    "TOPOLOGY_SEQUENTIAL",
    "_AGENTS_DIR",
    "_GENE_KINDS",
    "_SKILL_DOMAIN",
    "ArchiveDecision",
    "EvaluationContext",
    "Mapping",
    "Path",
    "QDArchive",
    "RoutingGenome",
    "SafetyAllowlist",
    "ScoredGenome",
    "Sequence",
    "_apply_gene_mutation",
    "_build_skill_domains",
    "_composite_fitness",
    "_dominant_skill_family",
    "_first_allowlist_violation",
    "_first_forbidden_marker",
    "_is_healthy_variant",
    "_jaccard",
    "_jitter_budget",
    "_jitter_temperature",
    "_load_agent_names",
    "_mutate_persona",
    "_mutate_sequence",
    "_mutate_topology",
    "_mutation_count",
    "_pick_neighbor",
    "_reorder_if_needed",
    "behavior_descriptor",
    "build_semantic_neighbors",
    "cost_bucket_for",
    "dataclass",
    "default_allowlist",
    "depth_bucket_for",
    "evaluate_and_archive",
    "field",
    "genome_distance",
    "is_safe",
    "logger",
    "logging",
    "mutate",
    "random",
    "replace",
]
