"""Tests de comparación iso-presupuesto (spec harness-evidence-suite, SP-03)."""

from __future__ import annotations

import pytest

from harness.evals.iso_budget import (
    ArmRun,
    Budget,
    BudgetExceeded,
    BudgetMeter,
    BudgetSpend,
    allocate_iso,
    compare_iso,
    fits,
    remaining,
)


def test_budget_validation_and_fits() -> None:
    """Budget rechaza negativos; fits compara los tres ejes."""
    with pytest.raises(ValueError):
        Budget(-1, 1)
    with pytest.raises(ValueError):
        Budget(1, 1, max_cost_usd=-0.1)
    budget = Budget(100, 5, 0.5)
    assert fits(budget, BudgetSpend(100, 5, 0.5))
    assert not fits(budget, BudgetSpend(101, 0, 0.0))
    assert not fits(budget, BudgetSpend(0, 6, 0.0))
    assert not fits(budget, BudgetSpend(0, 0, 0.6))


def test_remaining_clamps_to_zero() -> None:
    """El restante nunca es negativo."""
    budget = Budget(10, 2, 1.0)
    left = remaining(budget, BudgetSpend(4, 1, 0.25))
    assert left == Budget(6, 1, 0.75)
    assert remaining(budget, BudgetSpend(99, 99, 9.0)) == Budget(0, 0, 0.0)


def test_allocate_iso_gives_same_budget() -> None:
    """Todos los brazos reciben exactamente el mismo presupuesto."""
    budget = Budget(500, 10, 0.10)
    allocated = allocate_iso(["base", "candidate"], budget)
    assert allocated["base"] is budget
    assert allocated["candidate"] is budget
    with pytest.raises(ValueError):
        allocate_iso([], budget)


def test_meter_charges_and_blocks_overspend() -> None:
    """BudgetMeter acumula y no muta el consumo si excede."""
    meter = BudgetMeter(Budget(100, 3, 0.5))
    meter.charge(tokens=40, tool_calls=1, cost_usd=0.2)
    assert meter.spend == BudgetSpend(40, 1, 0.2)
    with pytest.raises(BudgetExceeded):
        meter.charge(tokens=61)
    assert meter.spend.tokens == 40
    with pytest.raises(ValueError):
        meter.charge(tokens=-1)
    assert meter.remaining() == Budget(60, 2, 0.3)


def test_compare_iso_valid_and_invalid() -> None:
    """Compara solo si ambos brazos respetan el presupuesto."""
    budget = Budget(100, 5, 1.0)
    base = ArmRun("base", False, BudgetSpend(100, 5, 1.0))
    cand = ArmRun("cand", True, BudgetSpend(50, 2, 0.5))
    diff = compare_iso(budget, base, cand)
    assert diff.valid
    assert diff.delta_pp == pytest.approx(100.0)
    assert diff.tokens_ratio == pytest.approx(0.5)
    over = ArmRun("over", True, BudgetSpend(101, 0, 0.0))
    invalid = compare_iso(budget, base, over)
    assert not invalid.valid
    assert "over" in invalid.reason


def test_compare_iso_zero_token_baseline() -> None:
    """Ratio con base sin tokens es 1.0 o infinito."""
    budget = Budget(10, 1, 0.0)
    base = ArmRun("base", True, BudgetSpend())
    same = compare_iso(budget, base, ArmRun("cand", True, BudgetSpend()))
    assert same.tokens_ratio == pytest.approx(1.0)
    grow = compare_iso(budget, base, ArmRun("cand", True, BudgetSpend(tokens=5)))
    assert grow.tokens_ratio == float("inf")


__all__ = []
