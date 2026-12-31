"""Tests del medidor de consumo y routing (spec harness-evidence-suite, SP-08)."""

from __future__ import annotations

import pytest

from harness.observability.usage_meter import ModelUsage, UsageEvent, UsageMeter


def test_usage_event_validation() -> None:
    """Rechaza negativos y modelos vacíos; expone total y clave."""
    event = UsageEvent("opencode-go", "deepseek", 10, 5, cost_usd=0.01, estimated_tokens=20)
    assert event.total_tokens == 15
    assert event.key == "opencode-go/deepseek"
    with pytest.raises(ValueError):
        UsageEvent("", "m", 1, 1)
    with pytest.raises(ValueError):
        UsageEvent("p", "m", -1, 1)
    with pytest.raises(ValueError):
        UsageEvent("p", "m", 1, 1, cost_usd=-0.1)


def test_meter_totals_and_calibration() -> None:
    """Agrega por modelo y mide la relación real/estimado."""
    meter = UsageMeter()
    assert meter.totals() == ModelUsage(0, 0, 0, 0.0, 0)
    assert meter.calibration_ratio() == pytest.approx(0.0)
    meter.record(UsageEvent("p", "a", 100, 50, 0.2, estimated_tokens=200))
    meter.record(UsageEvent("p", "a", 100, 50, 0.2, estimated_tokens=100))
    meter.record(UsageEvent("q", "b", 10, 5, 0.01, estimated_tokens=0))
    totals = meter.totals()
    assert (totals.calls, totals.total_tokens, totals.cost_usd) == (3, 315, 0.41)
    assert totals.mean_tokens == pytest.approx(105.0)
    per = meter.per_model()
    assert set(per) == {"p/a", "q/b"}
    assert per["p/a"].mean_cost == pytest.approx(0.2)
    assert meter.calibration_ratio() == pytest.approx(315 / 300, rel=1e-5)


def test_route_prefers_measured_cheapest_within_budget() -> None:
    """Elige el medido más barato que quepa en el presupuesto."""
    meter = UsageMeter()
    meter.record(UsageEvent("p", "cheap", 10, 10, 0.01))
    meter.record(UsageEvent("p", "pricey", 10, 10, 0.50))
    meter.record(UsageEvent("p", "huge", 500, 500, 0.001))
    chosen = meter.route(["p/pricey", "p/cheap", "p/huge"], budget_tokens=100)
    assert chosen == "p/cheap"
    assert meter.route(["p/pricey", "p/cheap"], budget_tokens=15) is None


def test_route_explores_unmeasured_and_edge_cases() -> None:
    """Explora el primer candidato sin medir; sin candidatos/presupuesto None."""
    meter = UsageMeter()
    assert meter.route([], budget_tokens=100) is None
    assert meter.route(["p/a"], budget_tokens=0) is None
    assert meter.route(["p/a", "p/b"], budget_tokens=100) == "p/a"
    meter.record(UsageEvent("p", "a", 10, 10, 0.01))
    assert meter.route(["p/a", "p/b"], budget_tokens=100) == "p/a"
    assert meter.route(["p/b", "p/c"], budget_tokens=100) == "p/b"


def test_report_shape() -> None:
    """report() incluye eventos, tokens, ratio y modelos."""
    meter = UsageMeter()
    meter.record(UsageEvent("p", "m", 20, 10, 0.02, estimated_tokens=30))
    report = meter.report()
    assert report["events"] == 1
    assert report["total_tokens"] == 30
    assert report["calibration_ratio"] == pytest.approx(1.0)
    models = report["models"]
    assert isinstance(models, dict)
    assert models["p/m"]["calls"] == 1
    assert models["p/m"]["mean_tokens"] == pytest.approx(30.0)


__all__ = []
