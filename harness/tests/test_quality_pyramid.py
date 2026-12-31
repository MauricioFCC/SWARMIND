"""Tests de la pirámide de confianza: correcciones → checks y evidencia (spec quality-pyramid).

Cubre:
  - `review_rules`: 6 reglas deterministas con diagnóstico WHAT/WHY/WHERE/FIX,
    cero falsos positivos en código limpio, orden estable y PBT de pureza;
  - `feature_map`: validación del mapa, evidencia con runner inyectable,
    determinismo del render (sin fecha/host);
  - CLIs `scripts/review_rules.py` y `scripts/feature_check.py` (exit 0/1/2).

Mutantes esperados:
  - desactivar RR001 → su fixture deja de detectarse;
  - añadir un año al render de evidencia → AC-QP8 falla;
  - aceptar ids duplicados en el mapa → AC-QP6 falla.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from harness.quality.feature_map import (
    EvidenceBundle,
    Feature,
    find_feature,
    load_feature_map,
    render_evidence,
    run_feature,
)
from harness.quality.review_rules import (
    DEFAULT_RULES,
    EnforcementLayer,
    Finding,
    render_findings,
    scan_paths,
    scan_text,
)

ROOT = Path(__file__).resolve().parents[2]
CLI_RULES = ROOT / "scripts" / "review_rules.py"
CLI_FEATURES = ROOT / "scripts" / "feature_check.py"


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
# AC-QP1..QP4 — review_rules
# ---------------------------------------------------------------------------

FIXTURES: dict[str, tuple[str, str]] = {
    "RR001": ("harness/x.py", "try:\n    x()\nexcept Exception:\n    pass\n"),
    "RR002": ("harness/y.py", "print('debug')\n"),
    "RR003": ("harness/z.py", "import sys\nsys.path.insert(0, '/tmp')\n"),
    "RR004": ("harness/w.py", "# TODO arreglar esto\nx = 1\n"),
    "RR005": ("harness/v.py", "def f(items=[]):\n    return items\n"),
    "RR006": (
        "harness/u.py",
        "# linea 1\n# linea 2\n# linea 3\n# linea 4\nx = 1\n",
    ),
}


@pytest.mark.parametrize("rule_id", sorted(FIXTURES))
def test_each_rule_detects_its_symptom(rule_id: str) -> None:
    """AC-QP1: cada regla detecta su fixture y el mensaje es accionable."""
    path, text = FIXTURES[rule_id]
    findings = scan_text(path, text)
    assert any(item.rule_id == rule_id for item in findings), findings
    rule = next(item for item in DEFAULT_RULES if item.id == rule_id)
    for marker in ("WHAT:", "WHY:", "WHERE:", "FIX:"):
        assert marker in rule.message, f"{rule_id} sin {marker}"
    assert rule.layer is EnforcementLayer.STATIC


def test_clean_code_has_no_findings() -> None:
    """AC-QP2: código limpio no produce hallazgos."""
    clean = (
        "import logging\n"
        "logger = logging.getLogger(__name__)\n"
        "\n"
        "def f(items=None):\n"
        '    """Docstring de contrato."""\n'
        "    try:\n"
        "        return items or []\n"
        "    except ValueError as exc:\n"
        '        logger.warning("fallo: %s", exc)\n'
        "        return []\n"
    )
    assert scan_text("harness/clean.py", clean) == []


def test_findings_are_stable_and_ordered() -> None:
    """AC-QP3: orden estable por línea y regla."""
    text = "# TODO uno\nprint('x')\n"
    first = scan_text("harness/order.py", text)
    second = scan_text("harness/order.py", text)
    assert first == second
    assert [item.line for item in first] == sorted(item.line for item in first)


def test_scan_is_linear_enough() -> None:
    """AC-QP4: 10 000 líneas con 6 reglas < 2 s."""
    text = "x = 1\n" * 10_000
    started = time.perf_counter()
    findings = scan_text("harness/big.py", text)
    elapsed = time.perf_counter() - started
    assert findings == []
    assert elapsed < 2.0, f"{elapsed:.3f}s"


def test_scan_paths_reads_python_files(tmp_path: Path) -> None:
    """AC-QP1: el escaneo por rutas encuentra el fixture en disco."""
    target = tmp_path / "mod.py"
    target.write_text("print('x')\n", encoding="utf-8")
    findings = scan_paths([tmp_path])
    assert any(item.rule_id == "RR002" for item in findings)


def test_render_findings_is_readable() -> None:
    """AC-QP1: render `path:line [ID] mensaje`."""
    finding = Finding(rule_id="RR001", path="a.py", line=3, message="WHAT: x")
    rendered = render_findings([finding])
    assert rendered.startswith("a.py:3 [RR001] WHAT: x")


# ---------------------------------------------------------------------------
# AC-QP6..QP8 — feature_map
# ---------------------------------------------------------------------------


def test_load_feature_map_valid(tmp_path: Path) -> None:
    """AC-QP6: mapa válido se carga como Features inmutables."""
    path = tmp_path / "map.json"
    path.write_text(
        json.dumps({"features": [{"id": "a", "description": "d", "command": ["echo", "ok"]}]}),
        encoding="utf-8",
    )
    features = load_feature_map(path)
    assert features[0].id == "a"
    assert features[0].expected_exit == 0


@pytest.mark.parametrize(
    "payload",
    [
        "{no json",
        json.dumps({"features": []}),
        json.dumps({"features": [{"id": "a", "command": []}]}),
        json.dumps(
            {
                "features": [
                    {"id": "a", "command": ["x"]},
                    {"id": "a", "command": ["y"]},
                ]
            }
        ),
    ],
)
def test_load_feature_map_rejects_invalid(tmp_path: Path, payload: str) -> None:
    """AC-QP6: JSON inválido, vacío, comando vacío o id duplicado → ValueError."""
    path = tmp_path / "bad.json"
    path.write_text(payload, encoding="utf-8")
    with pytest.raises(ValueError) as excinfo:
        load_feature_map(path)
    assert "WHAT:" in str(excinfo.value)
    assert "WHERE:" in str(excinfo.value)


def test_run_feature_captures_expected_exit() -> None:
    """AC-QP7: exit esperado → ok True y hash de stdout."""
    feature = Feature(id="demo", description="d", command=("echo", "ok"))

    def runner(command: tuple[str, ...], cwd: Path | None):
        return 0, "ok\n", 5

    evidence = run_feature(feature, runner=runner)
    assert evidence.ok is True
    assert evidence.exit_code == 0
    assert len(evidence.stdout_sha256) == 64


def test_run_feature_flags_unexpected_exit() -> None:
    """AC-QP7: exit distinto del esperado → ok False sin lanzar."""
    feature = Feature(id="demo", description="d", command=("false",))

    def runner(command: tuple[str, ...], cwd: Path | None):
        return 1, "", 3

    evidence = run_feature(feature, runner=runner)
    assert evidence.ok is False
    assert evidence.exit_code == 1


def test_find_feature_returns_none_for_unknown() -> None:
    """AC-QP7: feature desconocida no lanza; el CLI decide exit 2."""
    features = (Feature(id="a", description="d", command=("x",)),)
    assert find_feature(features, "a") is not None
    assert find_feature(features, "zzz") is None


def test_render_evidence_is_deterministic_and_context_free() -> None:
    """AC-QP8: render ordenado y sin fecha/hora/host ni rutas personales."""
    win_python = "C:" + "\\" + "Users" + "\\" + "ana" + "\\" + "python.exe"
    posix_python = "/" + "home" + "/" + "ana" + "/" + "python"
    bundles = [
        EvidenceBundle("b", (win_python, "echo", "2"), 0, True, "b" * 64, 2),
        EvidenceBundle("a", (posix_python, "echo", "1"), 0, True, "a" * 64, 1),
    ]
    first = render_evidence(bundles)
    second = render_evidence(list(reversed(bundles)))
    assert first == second
    for forbidden in ("2026", "T00:", "hostname", "USUARIO", "ana", "Users", "home"):
        assert forbidden not in first
    assert first.index("| a |") < first.index("| b |")
    assert "`python echo 1`" in first


# ---------------------------------------------------------------------------
# CLIs
# ---------------------------------------------------------------------------


def test_cli_review_rules_exit_codes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-QP5: exit 1 con hallazgos, 0 limpio y 2 con ruta inexistente."""
    module = _load_cli(CLI_RULES, "review_rules_cli_test")
    dirty = tmp_path / "dirty.py"
    dirty.write_text("print('x')\n", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["review_rules.py", "--paths", str(dirty)])
    assert module.main() == 1

    clean = tmp_path / "clean.py"
    clean.write_text("x = 1\n", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["review_rules.py", "--paths", str(clean)])
    assert module.main() == 0

    monkeypatch.setattr(sys, "argv", ["review_rules.py", "--paths", str(tmp_path / "nope")])
    assert module.main() == 2


def test_cli_feature_check_runs_map(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-QP7: el CLI ejecuta el mapa y devuelve 0 si todo pasa."""
    module = _load_cli(CLI_FEATURES, "feature_check_cli_test")
    command = [sys.executable, "-c", "print('ok')"]
    mapa = tmp_path / "map.json"
    mapa.write_text(
        json.dumps({"features": [{"id": "demo", "description": "d", "command": command}]}),
        encoding="utf-8",
    )
    monkeypatch.setattr(sys, "argv", ["feature_check.py", "--map", str(mapa), "--out", str(tmp_path)])
    assert module.main() == 0
    assert (tmp_path / "evidence.md").is_file()


# ---------------------------------------------------------------------------
# PBT
# ---------------------------------------------------------------------------


@given(st.text(max_size=200))
def test_p1_scan_is_pure(text: str) -> None:
    """P1: mismo texto → mismos hallazgos."""
    assert scan_text("harness/p1.py", text) == scan_text("harness/p1.py", text)


@given(st.integers(min_value=0, max_value=5))
def test_p2_adding_violation_increments_by_one(n: int) -> None:
    """P2: añadir un `print(` añade exactamente un hallazgo RR002."""
    base = "x = 1\n" * n
    before = [f for f in scan_text("harness/p2.py", base) if f.rule_id == "RR002"]
    after = [f for f in scan_text("harness/p2.py", base + "print('x')\n") if f.rule_id == "RR002"]
    assert len(after) == len(before) + 1
