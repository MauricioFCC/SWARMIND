"""Tests de la fachada `swarmind` y del paquete de contexto (spec swarmind-cli).

Contrato:
  - `build_brief` extrae título, ACs, diffstat, riesgos y respeta el presupuesto;
  - `saved_pct` correcto y render sin fecha/host/rutas personales;
  - el dispatcher enruta `plan`, `brief`, `audit`, `doctor`, `test`, `review` y
    devuelve exit 0/1/2 sin prompts interactivos.

Mutantes: quitar el recorte del brief rompe AC-CB4; ignorar ACs rompe AC-CB1.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from harness.quality.context_brief import build_brief, render_brief

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "scripts" / "swarmind.py"

SPEC = """# Spec demo

## Criterios de aceptación

- **AC-1** — el build pasa
- **AC-2** — sin secretos
"""

DIFF = """diff --git a/harness/a.py b/harness/a.py
--- a/harness/a.py
+++ b/harness/a.py
@@ -1 +1,2 @@
-x = 1
+x = 1
+y = 2
diff --git a/harness/tests/test_a.py b/harness/tests/test_a.py
--- a/harness/tests/test_a.py
+++ b/harness/tests/test_a.py
@@ -1 +1 @@
+def test_x(): pass
"""


def _load_cli():
    """Carga el CLI como módulo aislado.

    Returns:
        Módulo importado.
    """
    spec = importlib.util.spec_from_file_location("swarmind_cli_test", CLI)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# context_brief
# ---------------------------------------------------------------------------


def test_brief_extracts_title_and_criteria() -> None:
    """AC-CB1: título y ACs."""
    brief = build_brief(SPEC, DIFF)
    assert brief.title == "Spec demo"
    assert brief.criteria == (
        "**AC-1** — el build pasa",
        "**AC-2** — sin secretos",
    )


def test_brief_without_criteria() -> None:
    """AC-CB1: sin ACs devuelve tupla vacía."""
    assert build_brief("# Nota\n", DIFF).criteria == ()


def test_diffstat_counts_files() -> None:
    """AC-CB2: dos archivos, con añadidos/eliminados."""
    brief = build_brief(SPEC, DIFF)
    assert [item.path for item in brief.files] == [
        "harness/a.py",
        "harness/tests/test_a.py",
    ]
    assert brief.files[0].added == 2
    assert brief.files[0].removed == 1


def test_risks_detect_tests_sensitive_and_large() -> None:
    """AC-CB3: tests tocados, ruta sensible y diff grande."""
    diff = DIFF + "diff --git a/harness/auth.py b/harness/auth.py\n--- /dev/null\n+++ b/harness/auth.py\n"
    diff += "".join(f"+linea {i}\n" for i in range(250))
    brief = build_brief(SPEC, diff)
    assert "tests tocados" in brief.risks
    assert "ruta sensible" in brief.risks
    assert "diff grande" in brief.risks


def test_brief_respects_budget_and_marks_truncation() -> None:
    """AC-CB4: el render no excede el presupuesto + marca."""
    big = "".join(f"+linea {i}\n" for i in range(2_000))
    brief = build_brief(SPEC, big, max_chars=400)
    rendered = render_brief(brief)
    assert brief.truncated
    assert "[TRUNCADO:" in rendered
    assert len(rendered) <= 400 + len("[TRUNCADO: 999999 caracteres omitidos]")


def test_saved_pct_and_context_free() -> None:
    """AC-CB5: ahorro calculado y sin fecha/host/rutas personales."""
    brief = build_brief(SPEC, DIFF)
    rendered = render_brief(brief)
    assert 0.0 <= brief.saved_pct <= 100.0
    for forbidden in ("2026", "T00:", "USUARIO", "C:\\", "/home/"):
        assert forbidden not in rendered


@given(st.integers(min_value=200, max_value=2_000))
def test_p2_brief_never_exceeds_budget(limit: int) -> None:
    """P2: con cualquier presupuesto, el render cabe (marca incluida)."""
    big = "".join(f"+linea {i}\n" for i in range(500))
    rendered = render_brief(build_brief(SPEC, big, max_chars=limit))
    assert len(rendered) <= limit + len("[TRUNCADO: 999999 caracteres omitidos]")


@given(st.text(max_size=100))
def test_p1_brief_is_deterministic(text: str) -> None:
    """P1: mismo spec/diff → mismo brief."""
    first = build_brief(SPEC + text, DIFF)
    second = build_brief(SPEC + text, DIFF)
    assert first == second


def test_p3_adding_file_increments_files() -> None:
    """P3: un archivo más en el diff → un FileStat más."""
    extra = "diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n@@ -1 +1 @@\n+a\n"
    assert len(build_brief(SPEC, DIFF).files) + 1 == len(build_brief(SPEC, DIFF + extra).files)


# ---------------------------------------------------------------------------
# dispatcher
# ---------------------------------------------------------------------------


def test_cli_plan(capsys: pytest.CaptureFixture[str]) -> None:
    """plan enruta al playbook y devuelve 0."""
    module = _load_cli()
    assert module.main(["plan", "reproduce el bug"]) == 0
    out = capsys.readouterr().out
    assert "bug-fix" in out


def test_cli_brief(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """brief lee spec/diff y devuelve 0."""
    spec = tmp_path / "spec.md"
    diff = tmp_path / "d.diff"
    spec.write_text(SPEC, encoding="utf-8")
    diff.write_text(DIFF, encoding="utf-8")
    module = _load_cli()
    assert module.main(["brief", "--spec", str(spec), "--diff", str(diff)]) == 0
    out = capsys.readouterr().out
    assert "Brief" in out and "ahorro" in out.lower()


def test_cli_audit_strict(tmp_path: Path) -> None:
    """audit: 0 informativo, 1 strict con hallazgos."""
    dirty = tmp_path / "dirty.py"
    dirty.write_text("x = 1\n", encoding="utf-8")
    module = _load_cli()
    assert module.main(["audit", "--paths", str(tmp_path)]) == 0
    assert module.main(["audit", "--paths", str(tmp_path), "--strict"]) == 1


def test_cli_doctor_and_test_use_runner(capsys: pytest.CaptureFixture[str]) -> None:
    """doctor y test aceptan un runner inyectable y propagan el exit."""
    module = _load_cli()
    calls: list[tuple[str, ...]] = []

    def runner(command, cwd=None):
        calls.append(tuple(command))
        return 0, "ok", 5

    assert module.main(["doctor"], runner=runner) == 0
    assert calls, "doctor debe ejecutar checks"
    assert module.main(["test", "harness/tests/test_x.py"], runner=runner) == 0
    assert "ok" in capsys.readouterr().out


def test_cli_doctor_fails_on_runner_error() -> None:
    """doctor devuelve 1 si un check falla."""
    module = _load_cli()

    def runner(command, cwd=None):
        return 1, "fallo", 1

    assert module.main(["doctor"], runner=runner) == 1


def test_cli_usage_error() -> None:
    """Sin subcomando → exit 2 (argparse)."""
    module = _load_cli()
    with pytest.raises(SystemExit) as excinfo:
        module.main([])
    assert excinfo.value.code == 2


def test_cli_review(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """review genera el paquete y devuelve 0 si está aprobado."""
    spec = tmp_path / "spec.md"
    diff = tmp_path / "d.diff"
    spec.write_text(SPEC, encoding="utf-8")
    diff.write_text(DIFF, encoding="utf-8")
    module = _load_cli()
    assert module.main(["review", "--spec", str(spec), "--diff", str(diff)]) == 0
    assert "Revisión ciega" in capsys.readouterr().out


def test_cli_plan_json(capsys: pytest.CaptureFixture[str]) -> None:
    """plan --json es serializable."""
    module = _load_cli()
    assert module.main(["plan", "la busqueda va lenta", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["playbook"] == "perf"
