"""Tests asesinos para cubrir brechas de cobertura del CI T2 (4 paquetes)."""

from __future__ import annotations

import ast
import sys
import types
from pathlib import Path

import pytest

from harness.complex_problems.budget import AttackBudget, BudgetLadder
from harness.evals.eval_factory import EvalReport, EvalResult, EvalSuite, compare_reports
from harness.parallel.adaptive_pool import AdaptivePool
from harness.quality import (
    coverage_ratchet,
    mutation_generator,
    ratchet,
    shell_compress,
    silent_except,
)


class _FakeCompareOp(ast.cmpop):
    """Operador de comparacion no soportado por el generador."""


def _source_mutables() -> str:
    """Fuente con todos los nodos mutables y no mutables del generador."""
    return (
        "def f(a, b):\n"
        "    x = a + b\n"
        "    y = a and b\n"
        "    z = not a\n"
        "    w = -a\n"
        "    v = +a\n"
        "    a += 1\n"
        "    a |= b\n"
        "    a &= b\n"
        "    u = a @ b\n"
        "    n = ~a\n"
        "    p = a is b\n"
        "    q = a < b\n"
        "    flag = True\n"
        "    num = 1\n"
        "    txt = 'x'\n"
        "    r = None\n"
        "    return a\n"
        "def g():\n"
        "    return None\n"
        "def h():\n"
        "    return\n"
    )


def test_mutation_generator_operadores() -> None:
    """Cubre todos los operadores mutables y comparaciones no soportadas."""
    tree = ast.parse(_source_mutables())
    for node in ast.walk(tree):
        mutation_generator._build_mutation(node)
    empty = ast.Compare(left=ast.Constant(1), ops=[], comparators=[])
    fake = ast.Compare(
        left=ast.Constant(1), ops=[_FakeCompareOp()], comparators=[ast.Constant(2)]
    )
    assert mutation_generator._build_mutation(empty) is None
    assert mutation_generator._build_mutation(fake) is None
    assert mutation_generator._build_mutation(ast.Pass()) is None


def test_mutation_generator_errores_unparse_e_ids(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Cubre nodos ausentes, unparse fallido, fuente identica e ids unicos."""
    tree = ast.parse(_source_mutables())
    ref = ast.parse("x = 1 + 2")
    node = ref.body[0].value
    replacement = ast.Constant(value=0)
    assert mutation_generator._mutated_source(tree, node, replacement) is None
    missing = ast.Pass(lineno=99, col_offset=0, end_lineno=99, end_col_offset=4)
    assert mutation_generator._replace_node(ref, missing, ast.Pass()) is False

    def fail_unparse(_node: ast.AST) -> str:
        raise ValueError("unparse falla")

    monkeypatch.setattr(mutation_generator.ast, "unparse", fail_unparse)
    assert mutation_generator._mutated_source(ref, node, replacement) is None
    monkeypatch.undo()

    monkeypatch.setattr(mutation_generator, "_mutated_source", lambda *a, **k: "x = 1 + 2")
    seen: set[str] = set()
    result = mutation_generator._mutant_for_node(
        ref, node, "x = 1 + 2", "f.py", "harness", seen
    )
    assert result is None
    first = mutation_generator._unique_id("f.py", 1, 0, "lbl", "abcdef012345", seen)
    second = mutation_generator._unique_id("f.py", 1, 0, "lbl", "abcdef012345", seen)
    assert second == f"{first}#2"


def test_shell_compress_utilidades_limite() -> None:
    """Cubre JSON invalido, bordes en blanco y truncado por chars."""
    assert shell_compress._minify_json("{invalido") is None
    assert shell_compress._minify_json('  {"b": 1, "a": 2}  ') == '{"a":2,"b":1}'
    assert shell_compress._trim_blank_edges(["", "", "a", "", ""]) == ["a"]
    truncated, changed = shell_compress._truncate_chars("abcdefghij", 5)
    assert changed is True
    assert "TRUNCADO" in truncated


def test_silent_except_baseline_errores(tmp_path: Path) -> None:
    """Cubre baseline ausente, no-dict y corrupto en silent_except."""
    missing = tmp_path / "no.json"
    no_dict = tmp_path / "lista.json"
    no_dict.write_text("[1, 2]", encoding="utf-8")
    corrupt = tmp_path / "corrupt.json"
    corrupt.write_text("{mal", encoding="utf-8")
    assert silent_except.load_baseline(missing) == {}
    assert silent_except.load_baseline(no_dict) == {}
    assert silent_except.load_baseline(corrupt) == {}


def test_coverage_ratchet_y_ratchet_errores(tmp_path: Path) -> None:
    """Cubre ramas de error de coverage_ratchet y ratchet."""
    missing = tmp_path / "no.json"
    assert coverage_ratchet._percent(0, 0) == 100.0
    assert coverage_ratchet.aggregate({"harness/quality/x.py": {"summary": []}}) == {}
    assert coverage_ratchet.load_baseline(missing) == {}
    invalid = tmp_path / "invalid-cov.json"
    invalid.write_text('{"harness/quality": "no-numero"}', encoding="utf-8")
    corrupt_cov = tmp_path / "corrupt-cov.json"
    corrupt_cov.write_text("{mal", encoding="utf-8")
    non_dict = tmp_path / "nondict-cov.json"
    non_dict.write_text("[1]", encoding="utf-8")
    assert coverage_ratchet.load_baseline(invalid) == {}
    assert coverage_ratchet.load_baseline(corrupt_cov) == {}
    assert coverage_ratchet.load_baseline(non_dict) == {}
    with pytest.raises(ValueError):
        coverage_ratchet.load_report(missing)
    bad_json = tmp_path / "bad-report.json"
    bad_json.write_text("{mal", encoding="utf-8")
    with pytest.raises(ValueError):
        coverage_ratchet.load_report(bad_json)
    non_dict_report = tmp_path / "list-report.json"
    non_dict_report.write_text("[1]", encoding="utf-8")
    with pytest.raises(TypeError):
        coverage_ratchet.load_report(non_dict_report)
    assert ratchet.load_counts(missing) == {}
    assert ratchet.load_counts(non_dict) == {}
    assert ratchet.load_counts(bad_json) == {}


def test_compare_reports_y_validaciones() -> None:
    """Cubre compare_reports, validaciones y EvalSuite."""
    before_ok = EvalResult(layer="llm", metric="acc", value=0.9, threshold=0.5)
    before_bad = EvalResult(layer="llm", metric="lat", value=0.1, threshold=0.5)
    after_bad = EvalResult(layer="llm", metric="acc", value=0.1, threshold=0.5)
    after_ok = EvalResult(layer="llm", metric="lat", value=0.9, threshold=0.5)
    new_res = EvalResult(layer="rag", metric="recall", value=0.8, threshold=0.5)
    before = EvalReport.from_results("s", [before_ok, before_bad], 1.0)
    after = EvalReport.from_results("s", [after_bad, after_ok, new_res], 1.0)
    diff = compare_reports(before, after)
    assert diff.regressions == [after_bad]
    assert diff.improvements == [after_ok]
    assert diff.new == [new_res]
    with pytest.raises(TypeError):
        compare_reports("no-report", after)
    with pytest.raises(ValueError):
        EvalResult(layer="", metric="m", value=1.0, threshold=0.5)
    with pytest.raises(TypeError):
        EvalSuite(name="s").add_eval("no-valido")
    with pytest.raises(TypeError):
        EvalSuite(name="s").compare("no-suite")


def test_complex_problems_budget_rechaza_cap_cero() -> None:
    """Cubre el ValueError de episode_cap no positivo."""
    with pytest.raises(ValueError, match="episode_cap"):
        AttackBudget(BudgetLadder(rungs=(1,)), episode_cap=0)


def test_adaptive_pool_evalua_escalado_con_psutil(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Cubre _evaluate_scaling y _apply_scaling con psutil simulado."""
    fake = types.ModuleType("psutil")
    mem = types.SimpleNamespace(available=100 * 1024 * 1024, total=1024 * 1024 * 1024)
    fake.cpu_percent = lambda interval=0.1: 90.0
    fake.virtual_memory = lambda: mem
    fake._pswindows = types.SimpleNamespace(svmem=object())
    monkeypatch.setitem(sys.modules, "psutil", fake)
    pool = AdaptivePool(min_workers=1, max_workers=4, scale_interval=100)
    try:
        pool._current_max = 4
        pool._evaluate_scaling()
        assert pool._metrics.scaling_events >= 1
        assert pool._metrics.current_workers == 1
        pool._current_max = 10
        pool._apply_scaling(9, cpu_percent=50.0, mem_percent=50.0)
        assert pool._metrics.scaling_events >= 1
    finally:
        pool.shutdown()
