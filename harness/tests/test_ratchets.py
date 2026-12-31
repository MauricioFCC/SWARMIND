"""Tests de los ratchets SP-15, SP-16 fase 2 y SP-20.

Cubre logica pura y CLIs:
  - ``ratchet``: baseline JSON y evaluacion decrease-only.
  - ``mypy_ratchet``: parseo por paquete, version en ``uv.lock``, baseline
    con version y CLI ``--json/--write-baseline/--gate`` via ``--input``.
  - ``coverage_ratchet``: agregacion por paquete, descenso falla, mejora y
    paquete nuevo, reporte invalido y CLI.
  - ``review_ratchet``: conteo por ``rule_id`` y CLI con baseline.
  - PBT: agregar una linea de error mypy incrementa el total en 1.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from harness.quality import coverage_ratchet, mypy_ratchet, ratchet, review_ratchet
from harness.quality.review_rules import Finding

ROOT = Path(__file__).resolve().parents[2]


def _load_script(name: str) -> object:
    """Carga un script de ``scripts/`` como modulo aislado.

    Args:
        name: Nombre de archivo (p. ej. ``check_mypy_ratchet.py``).

    Returns:
        Modulo ejecutado.
    """
    path = ROOT / "scripts" / name
    spec = importlib.util.spec_from_file_location(name.replace(".py", ""), path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_ratchet_roundtrip_and_increase(tmp_path: Path) -> None:
    """El baseline se escribe ordenado y solo reporta subidas."""
    path = tmp_path / "base.json"
    ratchet.write_counts(path, {"b": 2, "a": 1})
    assert ratchet.load_counts(path) == {"a": 1, "b": 2}
    assert ratchet.evaluate_increase({"a": 1, "b": 2}, {"a": 1, "b": 2}) == []
    failures = ratchet.evaluate_increase({"a": 3, "c": 1}, {"a": 1})
    assert len(failures) == 2
    assert ratchet.load_counts(tmp_path / "ausente.json") == {}


def test_mypy_parse_errors_by_package() -> None:
    """Agrupa errores por primer nivel (Windows y POSIX) e ignora fuera."""
    output = (
        "harness\\memory_rag\\a.py:3: error: x [attr]\n"
        "harness/memory_rag/b.py:4: error: y [arg-type]\n"
        "harness/common.py:7: error: z [misc]\n"
        "scripts/tool.py:1: error: fuera\n"
        "Success: no issues found\n"
    )
    counts = mypy_ratchet.parse_errors(output)
    assert counts == {"harness/_root": 1, "harness/memory_rag": 2}


def test_mypy_version_lock_and_baseline(tmp_path: Path) -> None:
    """Lee version de lock y baseline; version distinta falla."""
    lock = tmp_path / "uv.lock"
    lock.write_text('[[package]]\nname = "mypy"\nversion = "2.3.1"\n', encoding="utf-8")
    assert mypy_ratchet.locked_version(lock) == "2.3.1"
    assert mypy_ratchet.parse_version("mypy 2.3.1 (compiled: yes)") == "2.3.1"
    base = tmp_path / "mypy.json"
    mypy_ratchet.write_baseline(base, {"harness/db": 1}, "2.3.1")
    counts, version = mypy_ratchet.load_baseline(base)
    assert counts == {"harness/db": 1} and version == "2.3.1"
    drift = mypy_ratchet.evaluate(counts, counts, current_version="2.4.0", baseline_version=version)
    assert drift and "version" in drift[0]


def test_mypy_cli_input_gate_and_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """CLI: baseline, gate verde, regresion y JSON estable con --input."""
    script = _load_script("check_mypy_ratchet.py")
    output = tmp_path / "mypy.txt"
    output.write_text("harness/db/a.py:1: error: boom\n", encoding="utf-8")
    base = tmp_path / "mypy_base.json"
    assert script.main(["--input", str(output), "--baseline", str(base), "--write-baseline"]) == 0
    assert script.main(["--input", str(output), "--baseline", str(base), "--gate"]) == 0
    capsys.readouterr()
    code = script.main(["--input", str(output), "--baseline", str(base), "--gate", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 0 and payload["counts"] == {"harness/db": 1}
    assert {"counts", "baseline", "failures", "total"} <= set(payload)


def test_mypy_cli_regression_returns_1(tmp_path: Path) -> None:
    """Un error nuevo en un paquete hace fallar --gate."""
    script = _load_script("check_mypy_ratchet.py")
    output = tmp_path / "mypy.txt"
    output.write_text("harness/db/a.py:1: error: boom\n", encoding="utf-8")
    base = tmp_path / "mypy_base.json"
    assert script.main(["--input", str(output), "--baseline", str(base), "--write-baseline"]) == 0
    output.write_text("harness/db/a.py:1: error: boom\nharness/db/b.py:2: error: boom\n", encoding="utf-8")
    assert script.main(["--input", str(output), "--baseline", str(base), "--gate"]) == 1


def test_mypy_pbt_add_error_increments_total() -> None:
    """P1: agregar una linea de error mypy incrementa el total en 1."""
    base = "harness/db/a.py:1: error: boom [misc]\n" * 2
    line = "harness/quality/x.py:9: error: nueva [misc]\n"

    @given(st.text(max_size=30).filter(lambda s: "\n" not in s))
    def _check(extra: str) -> None:
        before = sum(mypy_ratchet.parse_errors(base).values())
        after = sum(mypy_ratchet.parse_errors(base + line + f"# {extra}\n").values())
        assert after == before + 1

    _check()


def _report(covered: int, statements: int, extra: dict | None = None) -> dict:
    """Construye un reporte coverage.py minimo para pruebas."""
    files = {
        "harness/db/a.py": {"summary": {"covered_lines": covered, "num_statements": statements}},
        "harness\\common.py": {"summary": {"covered_lines": 1, "num_statements": 1}},
        "scripts/x.py": {"summary": {"covered_lines": 0, "num_statements": 5}},
    }
    if extra:
        files.update(extra)
    return {"files": files, "totals": {"percent_covered": 50.0}}


def test_coverage_aggregate_and_evaluate() -> None:
    """Agrega por paquete; descenso o paquete nuevo fallan; mejora pasa."""
    counts = coverage_ratchet.aggregate(_report(1, 4)["files"])
    assert counts == {"harness/_root": pytest.approx(100.0), "harness/db": pytest.approx(25.0)}
    baseline = {"harness/_root": 100.0, "harness/db": 25.0}
    assert coverage_ratchet.evaluate(counts, baseline) == []
    assert coverage_ratchet.evaluate({"harness/db": 20.0}, baseline)
    assert coverage_ratchet.evaluate({"harness/db": 30.0}, baseline) == []
    assert coverage_ratchet.evaluate({"harness/nuevo": 80.0}, baseline)


def test_coverage_load_report_errors(tmp_path: Path) -> None:
    """Reporte ausente lanza ValueError y sin files TypeError."""
    with pytest.raises(ValueError):
        coverage_ratchet.load_report(tmp_path / "falta.json")
    bad = tmp_path / "bad.json"
    bad.write_text("{}", encoding="utf-8")
    with pytest.raises(TypeError):
        coverage_ratchet.load_report(bad)


def test_coverage_cli_gate_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """CLI: write-baseline, gate verde, bajada -> 1, JSON con fallos."""
    script = _load_script("check_coverage_ratchet.py")
    report = tmp_path / "coverage.json"
    report.write_text(json.dumps(_report(1, 4)), encoding="utf-8")
    base = tmp_path / "cov_base.json"
    args = ["--report", str(report), "--baseline", str(base)]
    assert script.main([*args, "--write-baseline"]) == 0
    assert script.main([*args, "--gate"]) == 0
    report.write_text(json.dumps(_report(1, 5)), encoding="utf-8")
    capsys.readouterr()
    assert script.main([*args, "--gate", "--json"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["failures"] and payload["counts"]["harness/db"] < 25.0


def test_review_counts_and_cli(tmp_path: Path) -> None:
    """Conteo incluye reglas en 0 y la CLI falla si una regla sube."""
    counts = review_ratchet.count_findings([Finding("RR002", "harness/x.py", 1, "m")])
    assert counts["RR002"] == 1 and counts["RR001"] == 0
    root = tmp_path
    (root / "harness" / "pkg").mkdir(parents=True)
    (root / "harness" / "pkg" / "x.py").write_text("print('x')\n", encoding="utf-8")
    script = _load_script("check_review_rules_ratchet.py")
    baseline = tmp_path / "rules.json"
    args = ["--paths", str(root / "harness"), "--baseline", str(baseline)]
    assert script.main([*args, "--write-baseline"]) == 0
    assert script.main([*args, "--gate"]) == 0
    (root / "harness" / "pkg" / "y.py").write_text("print('y')\n", encoding="utf-8")
    assert script.main([*args, "--gate", "--json"]) == 1


def test_ratchet_pbt_counts_are_sorted_and_monotonic() -> None:
    """P1: evaluate_increase nunca falla si los conteos no suben."""
    @given(st.dictionaries(st.sampled_from(["a", "b", "c"]), st.integers(0, 9), max_size=3))
    def _check(base: dict[str, int]) -> None:
        assert ratchet.evaluate_increase(base, base) == []

    _check()
