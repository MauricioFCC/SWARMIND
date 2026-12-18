"""Tests del banco bloqueado por Harness Card (spec harness-evidence-suite, SP-02)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from harness.evals.locked_bench import (
    BenchTask,
    LockedBenchReport,
    load_tasks,
    make_demo_tasks,
    run_bench,
    verify_report,
    wilson_interval,
)


def test_wilson_interval_bounds() -> None:
    """El IC de Wilson respeta [0, 1] y contiene la proporción."""
    low, high = wilson_interval(5, 10)
    assert 0.0 <= low <= 0.5 <= high <= 1.0
    assert wilson_interval(0, 10)[0] == pytest.approx(0.0)
    assert wilson_interval(10, 10)[1] == pytest.approx(1.0)


def test_demo_tasks_are_50_unique() -> None:
    """El protocolo de demo produce 50 tareas con id único."""
    tasks = make_demo_tasks()
    assert len(tasks) == 50
    assert len({task.task_id for task in tasks}) == 50
    with pytest.raises(ValueError):
        make_demo_tasks(0)


def test_run_bench_offline_all_pass() -> None:
    """Un ejecutor siempre-True da pass rate 1 y CI alto."""
    tasks = make_demo_tasks(5)
    report = run_bench(tasks, lambda task, trial: True, trials=3, card_id="card-abc")
    assert isinstance(report, LockedBenchReport)
    assert (report.passed, report.total) == (15, 15)
    assert report.pass_rate == pytest.approx(1.0)
    assert report.ci_low <= 1.0
    assert len(report.results) == 15
    assert report.card_id == "card-abc"


def test_run_bench_mixed_and_verify_report() -> None:
    """Mezcla de aciertos calcula CI y el reporte serializado valida."""
    tasks = [BenchTask("a", "p"), BenchTask("b", "p"), BenchTask("c", "p"), BenchTask("d", "p")]
    report = run_bench(tasks, lambda task, trial: task.task_id in {"a", "b"}, trials=2)
    assert (report.passed, report.total) == (4, 8)
    assert report.pass_rate == pytest.approx(0.5)
    assert report.ci_low < 0.5 < report.ci_high
    assert verify_report(report.to_dict()) == []


def test_invalid_inputs_and_tampered_report() -> None:
    """Valida entradas inválidas y detecta reportes manipulados."""
    tasks = make_demo_tasks(2)
    with pytest.raises(ValueError):
        run_bench([], lambda t, i: True)
    with pytest.raises(ValueError):
        run_bench(tasks, lambda t, i: True, trials=0)
    with pytest.raises(ValueError):
        run_bench([BenchTask("x", "p"), BenchTask("x", "q")], lambda t, i: True)
    data = run_bench(tasks, lambda t, i: True).to_dict()
    data["passed"] = 0
    assert verify_report(data)


def test_load_tasks_jsonl(tmp_path: Path) -> None:
    """Carga JSONL con metadata y rechaza archivos inválidos."""
    path = tmp_path / "tasks.jsonl"
    lines = [
        json.dumps({"task_id": "t1", "prompt": "uno", "expected": "1", "metadata": {"b": 2, "a": 1}}),
        json.dumps({"task_id": "t2", "prompt": "dos"}),
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    tasks = load_tasks(path)
    assert tasks[0].metadata == (("a", "1"), ("b", "2"))
    assert tasks[1].expected == ""
    bad = tmp_path / "bad.jsonl"
    bad.write_text("{no-json}\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_tasks(bad)
    empty = tmp_path / "empty.jsonl"
    empty.write_text("\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_tasks(empty)


@given(st.integers(min_value=1, max_value=80), st.integers(min_value=0, max_value=80))
def test_property_wilson_contains_rate(n: int, raw: int) -> None:
    """PBT: el IC siempre contiene la proporción empírica."""
    successes = raw % (n + 1)
    low, high = wilson_interval(successes, n)
    rate = successes / n
    assert 0.0 <= low <= rate <= high <= 1.0


__all__ = []
