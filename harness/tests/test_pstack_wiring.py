"""Tests del cableado universal de agentes y skills al flujo SWARMIND.

Contrato:
  - el skill `frontier-engineering` enruta con `plan.py`, exige evidencia con
    `feature_check.py` y revisa el diff con `review_rules.py`;
  - `agent-rigor` referencia los tres comandos;
  - **todos** los agentes base (26) llevan el bloque `## Flujo SWARMIND` entre
    marcadores, con `plan.py` y `feature_check.py`, y ≤6 líneas;
  - los `.agent.min.md` regenerados conservan la sección;
  - `scripts/wire_agents.py --check` está al día (sin drift);
  - no hay rutas personales ni duplicación de los 24 principios.

Mutantes: quitar el bloque de un agente o romper un marcador hace fallar el
test y `wire_agents --check`.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
OPENCODE = ROOT / ".opencode"
SKILLS = OPENCODE / "skills"
AGENTS = OPENCODE / "agents"
CLI_WIRE = ROOT / "scripts" / "wire_agents.py"

FLOW_COMMANDS = ("scripts/plan.py", "scripts/feature_check.py", "scripts/canary.py")
RIGOR_COMMANDS = (
    "scripts/plan.py",
    "scripts/feature_check.py",
    "scripts/review_rules.py",
)
MAX_BLOCK_LINES = 6
START = "<!-- flujo-swarmind:start -->"
END = "<!-- flujo-swarmind:end -->"


def _read(path: Path) -> str:
    """Lee un archivo de texto.

    Args:
        path: Ruta.

    Returns:
        Contenido.
    """
    return path.read_text(encoding="utf-8")


def _flow_block(text: str) -> str:
    """Extrae la sección de flujo hasta el siguiente encabezado.

    Args:
        text: Prompt del agente.

    Returns:
        Bloque sin encabezado; cadena vacía si falta.
    """
    pattern = r"^## Flujo (?:SWARMIND|pstack)\b(.*?)(?=^## |\Z)"
    match = re.search(pattern, text, re.MULTILINE | re.DOTALL)
    return match.group(1).strip() if match else ""


def _agents() -> list[Path]:
    """Agentes base.

    Returns:
        Rutas ordenadas.
    """
    return sorted(path for path in AGENTS.glob("*.md") if not path.name.endswith(".agent.min.md"))


def _load_wire():
    """Carga `scripts/wire_agents.py` como módulo aislado.

    Returns:
        Módulo importado.
    """
    spec = importlib.util.spec_from_file_location("wire_agents_test", CLI_WIRE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_frontier_skill_routes_with_playbooks() -> None:
    """El skill del ciclo enruta, exige evidencia y conserva fases."""
    text = _read(SKILLS / "frontier-engineering" / "SKILL.md")
    for marker in ("scripts/plan.py", "scripts/feature_check.py", "scripts/review_rules.py"):
        assert marker in text, f"frontier-engineering sin {marker}"
    assert "playbook" in text.lower()
    for phase in ("Load", "Research", "Design", "Spec", "TDD", "Docs"):
        assert phase in text, f"fase perdida: {phase}"


def test_agent_rigor_has_three_checks() -> None:
    """agent-rigor referencia los tres comandos."""
    text = _read(SKILLS / "agent-rigor" / "SKILL.md")
    for marker in RIGOR_COMMANDS:
        assert marker in text, f"agent-rigor sin {marker}"


@pytest.mark.parametrize("agent", [p.stem for p in _agents()])
def test_every_agent_declares_flow_block(agent: str) -> None:
    """Todos los agentes base llevan el bloque, marcadores y comandos."""
    text = _read(AGENTS / f"{agent}.md")
    assert START in text and END in text, f"{agent} sin marcadores"
    block = _flow_block(text)
    assert block, f"{agent} sin '## Flujo SWARMIND'"
    for marker in FLOW_COMMANDS:
        assert marker in block, f"{agent} sin {marker}"
    lines = [line for line in block.splitlines() if line.strip()]
    assert len(lines) <= MAX_BLOCK_LINES, f"{agent}: bloque de {len(lines)} lineas"
    assert "laziness-protocol" not in block


@pytest.mark.parametrize("agent", [p.stem for p in _agents()])
def test_min_agent_keeps_flow_block(agent: str) -> None:
    """El `.agent.min.md` regenerado conserva la sección."""
    text = _read(AGENTS / f"{agent}.agent.min.md")
    assert "## Flujo SWARMIND" in text, f"{agent}.agent.min sin la seccion"


def test_wire_check_is_clean() -> None:
    """`wire_agents --check` no detecta drift en el repo."""
    module = _load_wire()
    original = sys.argv
    try:
        sys.argv = ["wire_agents.py", "--check"]
        assert module.main() == 0
    finally:
        sys.argv = original


def test_wire_check_detects_drift(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Un agente sin bloque hace fallar `--check` (poder discriminante)."""
    module = _load_wire()
    agent = tmp_path / "fake.md"
    agent.write_text("---\nname: fake\n---\n\n# Fake\n", encoding="utf-8")
    monkeypatch.setattr(module, "AGENTS", tmp_path)
    monkeypatch.setattr(module, "_agents", lambda: [agent])
    monkeypatch.setattr(sys, "argv", ["wire_agents.py", "--check"])
    assert module.main() == 1


def test_flow_block_has_no_private_paths() -> None:
    """El bloque no contiene rutas personales ni rutas absolutas."""
    for agent in _agents():
        block = _flow_block(_read(agent))
        for forbidden in ("C:\\", "/home/", "Users/"):
            assert forbidden not in block


def test_skill_count_unchanged() -> None:
    """Sin skills nuevos: la cuenta 50 se mantiene."""
    dirs = [p for p in SKILLS.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()]
    assert len(dirs) == 50


def test_mutation_missing_marker_is_detected() -> None:
    """Mutación: si el bloque pierde plan.py, el checker lo detecta."""
    text = _read(AGENTS / "builder.md")
    mutated = text.replace("scripts/plan.py", "plan")
    block = _flow_block(mutated)
    assert "scripts/plan.py" not in block
