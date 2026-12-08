"""Tests de la integración pstack: principios con nombre y playbooks (spec quality-pyramid §9).

Cubre:
  - 24 principios mapeados a códigos N1 existentes (sin huérfanos);
  - router determinista de 7 playbooks por intención;
  - render del plan con goal, pasos, evidencia y principios (sin fecha ni rutas);
  - CLI `scripts/plan.py` (texto y JSON).

Mutantes esperados:
  - dejar un principio sin código → AC-QP9 falla;
  - quitar el trigger de bug-fix → AC-QP10 falla;
  - inyectar un año en el render → AC-QP11 falla.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from harness.quality.playbooks import (
    PLAYBOOKS,
    Playbook,
    render_plan,
    select_playbook,
)
from harness.quality.principles import (
    PSTACK_PRINCIPLES,
    principles_for,
    render_table,
    unmapped_principles,
)

ROOT = Path(__file__).resolve().parents[2]
BASE_PRINCIPLES = ROOT / ".opencode" / "core" / "base_principles.md"
CLI_PLAN = ROOT / "scripts" / "plan.py"


def _n1_codes() -> set[str]:
    """Extrae los códigos del bloque N1 de la SSOT.

    Returns:
        Conjunto de códigos (p. ej. ``{"CLR", "GATE"}``).
    """
    text = BASE_PRINCIPLES.read_text(encoding="utf-8")
    start = text.index("```md")
    end = text.index("```", start + 5)
    return set(re.findall(r"^([A-Z][A-Z0-9]{1,4}):", text[start:end], re.MULTILINE))


def _load_cli(path: Path, name: str):
    """Carga un script CLI como módulo aislado.

    Args:
        path: Ruta del script.
        name: Nombre único del módulo.

    Returns:
        Módulo importado.
    """
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# AC-QP9 — principios mapeados
# ---------------------------------------------------------------------------


def test_all_principles_are_mapped() -> None:
    """AC-QP9: los 24 principios tienen al menos un código."""
    assert len(PSTACK_PRINCIPLES) == 24
    assert unmapped_principles() == ()


def test_every_cited_code_exists_in_n1() -> None:
    """AC-QP9: ningún principio cita un código ausente de la SSOT."""
    n1 = _n1_codes()
    for principle in PSTACK_PRINCIPLES:
        assert principle.codes, principle.name
        missing = sorted(set(principle.codes) - n1)
        assert not missing, f"{principle.name} cita codigos fuera del N1: {missing}"


def test_principles_for_code_returns_inverse_index() -> None:
    """AC-QP9: el índice inverso devuelve los principios de un código."""
    matches = principles_for("GATE")
    assert matches
    assert all("GATE" in item.codes for item in matches)


def test_render_table_lists_every_principle() -> None:
    """AC-QP9: la tabla incluye las 24 filas."""
    table = render_table()
    assert table.count("\n|") >= 24
    assert "laziness-protocol" in table


# ---------------------------------------------------------------------------
# AC-QP10 — router
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("task", "expected"),
    [
        ("repro first: the export writes duplicate rows", "bug-fix"),
        ("la busqueda va lenta, mide latencia p95", "perf"),
        ("refactoriza este modulo sin cambiar comportamiento", "refactor"),
        ("haz un prototipo para decidir el formato", "prototype"),
        ("prepara el PR y aterriza el stack", "shipping"),
        ("explica como funciona el router", "investigation"),
        ("implementa exportacion CSV con tests", "feature"),
    ],
)
def test_router_selects_playbook(task: str, expected: str) -> None:
    """AC-QP10: cada intención conocida enruta a su playbook."""
    assert select_playbook(task).id == expected


def test_router_default_is_feature() -> None:
    """AC-QP10: una tarea sin señal cae en feature (no en investigación)."""
    assert select_playbook("hazlo").id == "feature"


def test_playbooks_reference_existing_principles() -> None:
    """P5: cada playbook cita ≥1 principio existente."""
    names = {principle.name for principle in PSTACK_PRINCIPLES}
    for playbook in PLAYBOOKS:
        assert playbook.principles, playbook.id
        assert set(playbook.principles) <= names, playbook.id


# ---------------------------------------------------------------------------
# AC-QP11 — render del plan
# ---------------------------------------------------------------------------


def test_render_plan_has_goal_steps_and_evidence() -> None:
    """AC-QP11: el plan reafirma el goal y exige evidencia."""
    playbook = select_playbook("reproduce el bug y arreglalo")
    plan = render_plan("reproduce el bug y arreglalo", playbook)
    assert "reproduce el bug y arreglalo" in plan
    assert "Pasos" in plan
    assert "Evidencia" in plan
    assert "Principios" in plan


def test_render_plan_is_context_free() -> None:
    """AC-QP11: sin fecha, host ni rutas personales."""
    plan = render_plan("arregla el bug", select_playbook("arregla el bug"))
    for forbidden in ("2026", "T00:", "USUARIO", "C:\\", "/home/"):
        assert forbidden not in plan


def test_playbook_dataclass_is_frozen() -> None:
    """Inmutabilidad del playbook."""
    playbook = PLAYBOOKS[0]
    assert isinstance(playbook, Playbook)
    with pytest.raises(FrozenInstanceError):
        playbook.id = "otro"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# AC-QP12 — CLI
# ---------------------------------------------------------------------------


def test_cli_plan_text_and_json(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """AC-QP12: texto por defecto y JSON con las claves esperadas."""
    module = _load_cli(CLI_PLAN, "plan_cli_test")
    monkeypatch.setattr(sys, "argv", ["plan.py", "reproduce el bug", "--json"])
    assert module.main() == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["playbook"] == "bug-fix"
    assert payload["steps"] and payload["evidence"] and payload["principles"]

    monkeypatch.setattr(sys, "argv", ["plan.py", "reproduce el bug"])
    assert module.main() == 0
    assert "bug-fix" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# PBT
# ---------------------------------------------------------------------------


@given(st.text(max_size=120))
def test_p4_router_is_pure(task: str) -> None:
    """P4: mismo texto → mismo playbook."""
    assert select_playbook(task).id == select_playbook(task).id
