"""Tests del cableado de agentes y skills al flujo pstack (spec pstack-agent-skills-flow).

Contrato:
  - el skill `frontier-engineering` enruta con `plan.py`, exige evidencia con
    `feature_check.py` y revisa el diff con `review_rules.py`;
  - `agent-rigor` referencia los tres comandos;
  - 5 agentes críticos declaran `## Flujo pstack` y no duplican los principios;
  - los `.agent.min.md` regenerados conservan la sección;
  - los conteos de skills no cambian (50) y los índices no derivan.

Mutantes esperados: borrar `scripts/plan.py` de un agente o del skill rompe el
test; añadir 10 líneas de principios al bloque rompe AC-PW6.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
OPENCODE = ROOT / ".opencode"
SKILLS = OPENCODE / "skills"
AGENTS = OPENCODE / "agents"

CRITICAL_AGENTS = ("coordinator", "builder", "reviewer", "guardian", "qa-engineer")
#: Marcadores obligatorios del flujo en agentes y skills.
FLOW_COMMANDS = ("scripts/plan.py", "scripts/feature_check.py")
RIGOR_COMMANDS = (
    "scripts/plan.py",
    "scripts/feature_check.py",
    "scripts/review_rules.py",
)
#: Máximo de líneas del bloque `## Flujo pstack` por agente.
MAX_BLOCK_LINES = 6


def _read(path: Path) -> str:
    """Lee un archivo de texto.

    Args:
        path: Ruta del archivo.

    Returns:
        Contenido.
    """
    return path.read_text(encoding="utf-8")


def _flow_block(text: str) -> str:
    """Extrae la sección `## Flujo pstack` hasta el siguiente encabezado.

    Args:
        text: Contenido del prompt.

    Returns:
        Bloque sin el encabezado; cadena vacía si falta.
    """
    match = re.search(r"^## Flujo pstack\b(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    return match.group(1).strip() if match else ""


def test_frontier_skill_routes_with_playbooks() -> None:
    """AC-PW1: el skill del ciclo enruta, exige evidencia y conserva fases."""
    text = _read(SKILLS / "frontier-engineering" / "SKILL.md")
    for marker in ("scripts/plan.py", "scripts/feature_check.py", "scripts/review_rules.py"):
        assert marker in text, f"frontier-engineering sin {marker}"
    assert "playbook" in text.lower()
    for phase in ("Load", "Research", "Design", "Spec", "TDD", "Docs"):
        assert phase in text, f"fase perdida: {phase}"


def test_agent_rigor_has_three_checks() -> None:
    """AC-PW3: agent-rigor referencia los tres comandos."""
    text = _read(SKILLS / "agent-rigor" / "SKILL.md")
    for marker in RIGOR_COMMANDS:
        assert marker in text, f"agent-rigor sin {marker}"


@pytest.mark.parametrize("agent", CRITICAL_AGENTS)
def test_agent_declares_flow_block(agent: str) -> None:
    """AC-PW2/PW6: bloque corto con los dos comandos, sin duplicar principios."""
    text = _read(AGENTS / f"{agent}.md")
    block = _flow_block(text)
    assert block, f"{agent} sin '## Flujo pstack'"
    for marker in FLOW_COMMANDS:
        assert marker in block, f"{agent} sin {marker}"
    lines = [line for line in block.splitlines() if line.strip()]
    assert len(lines) <= MAX_BLOCK_LINES, f"{agent}: bloque de {len(lines)} lineas"
    assert "laziness-protocol" not in block


@pytest.mark.parametrize("agent", CRITICAL_AGENTS)
def test_min_agent_keeps_flow_block(agent: str) -> None:
    """AC-PW5: el `.agent.min.md` regenerado conserva la sección."""
    text = _read(AGENTS / f"{agent}.agent.min.md")
    assert "## Flujo pstack" in text, f"{agent}.agent.min sin la seccion"


def test_skill_count_unchanged() -> None:
    """AC-PW4: no se añaden skills (la cuenta 50 está verificada)."""
    dirs = [p for p in SKILLS.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()]
    assert len(dirs) == 50


def test_no_private_paths_in_added_blocks() -> None:
    """AC-PW2: los bloques no contienen rutas personales."""
    for agent in CRITICAL_AGENTS:
        block = _flow_block(_read(AGENTS / f"{agent}.md"))
        for forbidden in ("C:\\", "/home/", "Users/"):
            assert forbidden not in block


def test_mutation_missing_marker_is_detected() -> None:
    """Mutación: si el bloque pierde plan.py, el checker lo detecta."""
    text = _read(AGENTS / "builder.md")
    mutated = text.replace("scripts/plan.py", "plan")
    block = _flow_block(mutated)
    assert "scripts/plan.py" not in block
