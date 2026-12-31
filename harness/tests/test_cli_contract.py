"""Tests del contrato de CLI para agentes (spec cli-contract).

Contrato:
  - `input` sin escape → ERROR; con `--non-interactive` → sin ERROR;
  - destructivo sin `--dry-run` → WARN; con → sin WARN;
  - faltar `--json`/`Uso:`/`Exit:`/`WHAT:` añade WARN;
  - script limpio → [];
  - PBT determinismo y monotonía;
  - CLI 0/1/2 y `--json`.

Mutantes: quitar la regla interactive o la de dry-run rompe AC-CL1/2.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from harness.quality.cli_contract import (
    CliIssue,
    Severity,
    audit_paths,
    audit_text,
    has_errors,
    render,
)

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "scripts" / "cli_audit.py"

CLEAN = '''"""Tool.

Uso:
    python scripts/tool.py --json
    python scripts/tool.py --dry-run

Exit: 0 ok, 1 fallo, 2 uso.
"""
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--json", action="store_true")
parser.add_argument("--dry-run", action="store_true")
parser.error("WHAT: falta algo")
'''


def _rules(issues: list[CliIssue]) -> set[str]:
    """Ids de reglas presentes.

    Args:
        issues: Hallazgos.

    Returns:
        Conjunto de reglas.
    """
    return {item.rule for item in issues}


def _load_cli():
    """Carga el CLI como módulo aislado.

    Returns:
        Módulo importado.
    """
    spec = importlib.util.spec_from_file_location("cli_audit_test", CLI)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_interactive_without_escape_is_error() -> None:
    """AC-CL1: input sin escape bloquea a los agentes."""
    issues = audit_text("scripts/a.py", "respuesta = input('nombre: ')\n")
    assert any(item.rule == "interactive" and item.severity is Severity.ERROR for item in issues)
    assert has_errors(issues)


def test_interactive_with_escape_is_allowed() -> None:
    """AC-CL1: `--non-interactive` neutraliza el ERROR."""
    text = "parser.add_argument('--non-interactive')\nrespuesta = input('x: ')\n"
    issues = audit_text("scripts/a.py", text)
    assert "interactive" not in _rules(issues)


def test_destructive_without_dry_run_warns() -> None:
    """AC-CL2: rmtree sin `--dry-run` avisa."""
    issues = audit_text("scripts/b.py", "import shutil\nshutil.rmtree('x')\n")
    assert "no-dry-run" in _rules(issues)


def test_destructive_with_dry_run_is_clean() -> None:
    """AC-CL2: con `--dry-run` no hay aviso de destructivo."""
    text = "import shutil\nshutil.rmtree('x')\nparser.add_argument('--dry-run')\n"
    assert "no-dry-run" not in _rules(audit_text("scripts/b.py", text))


def test_missing_contract_markers_warn() -> None:
    """AC-CL3: faltan json/uso/exit/errores → WARN correspondientes."""
    issues = audit_text("scripts/c.py", "x = 1\n")
    rules = _rules(issues)
    assert {"no-json", "no-usage", "no-exit", "no-actionable"} <= rules


def test_clean_script_has_no_issues() -> None:
    """AC-CL3: el fixture limpio no produce hallazgos."""
    assert audit_text("scripts/tool.py", CLEAN) == []


def test_audit_paths_and_render(tmp_path: Path) -> None:
    """AC-CL3: audita directorios y renderiza una línea por issue."""
    target = tmp_path / "x.py"
    target.write_text("x = 1\n", encoding="utf-8")
    issues = audit_paths([tmp_path])
    assert issues
    line = render(issues[:1])
    assert "[NO-ACTIONABLE]" in line and "warn:" in line


def test_cli_exit_codes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-CL5: 0 informativo, 1 strict, 2 ruta inexistente."""
    dirty = tmp_path / "dirty.py"
    dirty.write_text("x = 1\n", encoding="utf-8")
    module = _load_cli()
    monkeypatch.setattr(sys, "argv", ["cli_audit.py", "--paths", str(dirty)])
    assert module.main() == 0
    monkeypatch.setattr(sys, "argv", ["cli_audit.py", "--paths", str(dirty), "--strict"])
    assert module.main() == 1
    monkeypatch.setattr(sys, "argv", ["cli_audit.py", "--paths", str(tmp_path / "nope")])
    assert module.main() == 2


def test_cli_json(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    """AC-CL5: `--json` emite una lista serializable."""
    dirty = tmp_path / "dirty.py"
    dirty.write_text("x = 1\n", encoding="utf-8")
    module = _load_cli()
    monkeypatch.setattr(sys, "argv", ["cli_audit.py", "--paths", str(dirty), "--json"])
    assert module.main() == 0
    payload = json.loads(capsys.readouterr().out)
    assert isinstance(payload, list) and payload[0]["rule"]


@given(st.text(max_size=200))
def test_p1_audit_is_stable(text: str) -> None:
    """P1: mismo texto → mismos issues."""
    assert audit_text("scripts/p.py", text) == audit_text("scripts/p.py", text)


@given(st.integers(min_value=0, max_value=5))
def test_p2_adding_input_adds_one_error(n: int) -> None:
    """P2: añadir `input(` añade exactamente un ERROR interactive."""
    base = "x = 1\n" * n
    before = [i for i in audit_text("scripts/p.py", base) if i.rule == "interactive"]
    after = [i for i in audit_text("scripts/p.py", base + "v = input('x')\n") if i.rule == "interactive"]
    assert len(after) == len(before) + 1


def test_warning_counts_and_gate_rules() -> None:
    """SP-20: baseline por regla de WARN; ERROR siempre falla."""
    module = _load_cli()
    warn_issues = audit_text("scripts/w.py", "x = 1\n")
    counts = module.warning_counts(warn_issues)
    assert counts == {"no-actionable": 1, "no-exit": 1, "no-json": 1, "no-usage": 1}
    assert module.evaluate_gate(warn_issues, counts) == []
    assert module.evaluate_gate(warn_issues, {}) != []
    error_issue = CliIssue("interactive", Severity.ERROR, "scripts/e.py", "prompt")
    failures = module.evaluate_gate([error_issue], {})
    assert any("ERROR interactive" in item for item in failures)


def test_cli_gate_and_write_baseline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """SP-20: --write-baseline + --gate verde; WARN nuevo devuelve 1."""
    dirty = tmp_path / "dirty.py"
    dirty.write_text("x = 1\n", encoding="utf-8")
    base = tmp_path / "cli_base.json"
    module = _load_cli()
    common = ["cli_audit.py", "--paths", str(tmp_path), "--baseline", str(base)]
    monkeypatch.setattr(sys, "argv", [*common, "--write-baseline"])
    assert module.main() == 0
    monkeypatch.setattr(sys, "argv", [*common, "--gate"])
    assert module.main() == 0
    other = tmp_path / "other.py"
    other.write_text("y = 2\n", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [*common, "--gate"])
    assert module.main() == 1
