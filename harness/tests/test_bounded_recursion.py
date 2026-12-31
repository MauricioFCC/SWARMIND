"""Tests para BoundedRecursion (Spec recursive-harness-optimization)."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from harness.evolve_loop.bounded_recursion import BoundedRecursion, RecursionBudget


def test_bounded_recursion_respects_max_depth():
    calls = []

    def score_fn(depth, state):
        calls.append(depth)
        return float(depth)

    br = BoundedRecursion(score_fn=score_fn, budget=RecursionBudget(max_depth=3, max_tokens=10000, timeout_sec=10))
    res = br.run(initial=None)
    assert res["depth_used"] <= 3
    assert len(res["history"]) <= 3
    assert res["best_depth"] == 2  # scores 0,1,2 -> best at depth 2


def test_bounded_recursion_early_stop():
    # score always 0.5 -> no improvement after first -> early stop after patience
    def score_fn(depth, state):
        return 0.5

    br = BoundedRecursion(score_fn=score_fn, budget=RecursionBudget(max_depth=10, max_tokens=100000, timeout_sec=10), patience=2)
    res = br.run()
    assert res["stopped_reason"] == "early_stop_convergence"
    assert len(res["history"]) <= 3


def test_bounded_recursion_budget_tokens():
    def score_fn(depth, state):
        return 0.1

    br = BoundedRecursion(score_fn=score_fn, budget=RecursionBudget(max_depth=100, max_tokens=150, timeout_sec=10))
    res = br.run()
    assert res["tokens_used"] <= 150 or res["stopped_reason"] in ("budget_exhausted", "early_stop_convergence")


def test_recursion_budget_exhausted():
    b = RecursionBudget(max_depth=2, max_tokens=1000, timeout_sec=10)
    b.record(depth=2)
    assert b.exhausted()


def test_bounded_recursion_handles_error():
    def score_fn(depth, state):
        if depth == 1:
            raise RuntimeError("boom")
        return 0.5

    br = BoundedRecursion(score_fn=score_fn, budget=RecursionBudget(max_depth=5, max_tokens=10000, timeout_sec=10))
    res = br.run()
    assert res["stopped_reason"] == "error"
    assert len(res["history"]) == 1


def test_max_depth_cero_no_itera():
    """Un presupuesto con max_depth=0 no invoca score_fn."""
    calls = []

    def score_fn(depth, state):
        calls.append(depth)
        return 1.0

    res = BoundedRecursion(
        score_fn=score_fn,
        budget=RecursionBudget(max_depth=0, max_tokens=100, timeout_sec=10),
    ).run()
    assert calls == []
    assert res["history"] == []
    assert res["stopped_reason"] == "no_iterations"


def test_patience_menor_que_uno_se_normaliza():
    """patience <= 0 se trata como 1 (nunca bucle infinito)."""
    br = BoundedRecursion(
        score_fn=lambda _d, _s: 0.5,
        budget=RecursionBudget(max_depth=10, max_tokens=10000, timeout_sec=10),
        patience=0,
    )
    res = br.run()
    assert res["stopped_reason"] == "early_stop_convergence"
    assert len(res["history"]) <= 2


@given(
    max_depth=st.integers(min_value=0, max_value=8),
    max_tokens=st.integers(min_value=0, max_value=1200),
    patience=st.integers(min_value=1, max_value=4),
)
@settings(max_examples=40, deadline=None)
def test_pbt_limites_de_recursion(max_depth: int, max_tokens: int, patience: int) -> None:
    """PBT: profundidad, historial y tokens respetan el presupuesto."""
    br = BoundedRecursion(
        score_fn=lambda depth, _state: float(depth),
        budget=RecursionBudget(
            max_depth=max_depth, max_tokens=max_tokens, timeout_sec=10.0
        ),
        patience=patience,
    )
    res = br.run()
    assert res["depth_used"] <= max_depth
    assert len(res["history"]) <= max_depth
    assert res["tokens_used"] <= max_tokens + 100
    assert res["best_depth"] <= max(0, max_depth - 1)


@given(
    patience=st.integers(min_value=1, max_value=5),
    score=st.floats(min_value=-100.0, max_value=100.0, allow_nan=False),
)
@settings(max_examples=30, deadline=None)
def test_pbt_early_stop_convergente(patience: int, score: float) -> None:
    """PBT: score constante corta en <= patience+1 iteraciones."""
    br = BoundedRecursion(
        score_fn=lambda _d, _s: score,
        budget=RecursionBudget(max_depth=20, max_tokens=10000, timeout_sec=10.0),
        patience=patience,
    )
    res = br.run()
    assert res["stopped_reason"] == "early_stop_convergence"
    assert len(res["history"]) <= patience + 1


@given(
    tokens=st.integers(min_value=-500, max_value=500),
    depth=st.integers(min_value=-100, max_value=100),
)
@settings(max_examples=40, deadline=None)
def test_pbt_budget_record_no_negativos(tokens: int, depth: int) -> None:
    """PBT: record ignora consumos negativos y es monotono."""
    budget = RecursionBudget(max_depth=5, max_tokens=1000, timeout_sec=10.0)
    budget.record(tokens=tokens, depth=depth)
    assert budget.tokens_used >= 0
    assert budget.depth_used >= 0
    assert budget.tokens_used == max(0, tokens)
    assert budget.depth_used == max(0, depth)
