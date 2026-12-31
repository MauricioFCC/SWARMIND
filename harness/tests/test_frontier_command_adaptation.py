"""Contrato de adaptacion del comando /frontera a stack y docs del proyecto."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMMAND = ROOT / ".opencode" / "commands" / "frontera.md"
SKILL = ROOT / ".opencode" / "skills" / "frontier-engineering"
REFERENCE = SKILL / "reference" / "project-adaptation.md"


def test_comando_frontera_es_adaptativo_y_terso() -> None:
    """Mantiene fases/SSOT y delega la matriz de stack a la referencia."""
    raw = COMMAND.read_text(encoding="utf-8")
    body = raw.split("---", 2)[2]
    assert len(raw) <= 1200
    for token in (
        "frontier-engineering", "AGENTS.md", "README/docs", "project-adaptation.md",
        "stack/lenguaje", "gates del stack", "otro lenguaje", "docs proyecto",
        "solo si aplica", "publish.py",
    ):
        assert token in body, token
    for phase in ("Load", "Research", "Design", "Spec", "TDD", "Docs"):
        assert phase in body
    assert "ruff-ratchet" not in body and "pep649" not in body


def test_referencia_cubre_lenguajes_y_situaciones() -> None:
    """La matriz cubre stacks reales, docs-only, monorepo, legacy y principios."""
    ref = REFERENCE.read_text(encoding="utf-8")
    for token in (
        "Python", "Rust", "JavaScript", "Go", "Java", "Ruby", "Shell",
        "Docs-only", "Monorepo", "Legacy", "O(·)", "RSF/FRS", "VER", "IDP",
        "no ejecutes gates de un lenguaje", "AGENTS.md", "convención",
    ):
        assert token in ref, token


def test_skill_enlaza_referencia_y_no_exige_gates_python() -> None:
    """SKILL.md/min referencian la guia y cierran con gates del stack detectado."""
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    mini = (SKILL / "SKILL.min.md").read_text(encoding="utf-8")
    for text in (skill, mini):
        assert "reference/project-adaptation.md" in text
        assert "gates del stack" in text or "gate" in text
    assert "Adaptación al proyecto" in skill
    assert "gates verdes **del stack detectado**" in skill
    assert "ruff-ratchet, preview, pep649" not in skill
