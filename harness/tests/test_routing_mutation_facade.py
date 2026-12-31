"""Tests de contrato de la fachada routing_mutation (SP-18 strangler).

Verifica que la fachada re-exporta los simbolos historicos, que apuntan a los
mismos objetos que los submodulos nuevos y que ningun modulo del split supera
el limite de 500 lineas.
"""

from __future__ import annotations

from pathlib import Path

import harness.orchestrator.routing_mutation as facade
from harness.orchestrator import (
    routing_mutation_archive,
    routing_mutation_descriptor,
    routing_mutation_evaluate,
    routing_mutation_mutate,
    routing_mutation_safety,
    routing_mutation_schema,
)

_PUBLIC_SYMBOLS = (
    "ARCHIVED_REASON",
    "ArchiveDecision",
    "EQUIVALENT_REASON",
    "EvaluationContext",
    "QDArchive",
    "RoutingGenome",
    "SAFE_REASON",
    "SafetyAllowlist",
    "ScoredGenome",
    "TOPOLOGY_SEQUENTIAL",
    "TOPOLOGIES",
    "behavior_descriptor",
    "build_semantic_neighbors",
    "cost_bucket_for",
    "default_allowlist",
    "depth_bucket_for",
    "evaluate_and_archive",
    "genome_distance",
    "is_safe",
    "mutate",
)

_SPLIT_MODULES = (
    "routing_mutation.py",
    "routing_mutation_schema.py",
    "routing_mutation_descriptor.py",
    "routing_mutation_archive.py",
    "routing_mutation_safety.py",
    "routing_mutation_mutate.py",
    "routing_mutation_evaluate.py",
)


def test_facade_reexports_historical_symbols() -> None:
    """La fachada conserva todos los simbolos publicos historicos."""
    missing = sorted(name for name in _PUBLIC_SYMBOLS if not hasattr(facade, name))
    assert missing == []


def test_facade_symbols_are_same_objects_as_submodules() -> None:
    """Los re-exports apuntan a los objetos reales de cada submodulo."""
    assert facade.RoutingGenome is routing_mutation_schema.RoutingGenome
    assert facade.QDArchive is routing_mutation_archive.QDArchive
    assert facade.genome_distance is routing_mutation_descriptor.genome_distance
    assert facade.is_safe is routing_mutation_safety.is_safe
    assert facade.mutate is routing_mutation_mutate.mutate
    assert facade.evaluate_and_archive is routing_mutation_evaluate.evaluate_and_archive


def test_split_modules_respect_line_limit() -> None:
    """Ningun modulo del split supera 500 lineas."""
    orchestrator = Path(__file__).resolve().parents[1] / "orchestrator"
    sizes = {
        name: len((orchestrator / name).read_text(encoding="utf-8").splitlines())
        for name in _SPLIT_MODULES
    }
    over = {name: size for name, size in sizes.items() if size > 500}
    assert over == {}
