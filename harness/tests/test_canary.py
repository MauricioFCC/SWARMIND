"""Tests del canary de prompts/skills (spec canary-rollout).

Contrato:
  - cota de Wilson correcta y acotada a [0, 1];
  - HOLD con muestra insuficiente, ROLLBACK con fallo crítico o cota inferior
    por encima del umbral, PROMOTE con cota superior por debajo;
  - asignación determinista por hash y reparto ≈percent;
  - plan de etapas que se detiene en la primera que no promueve;
  - CLI con exit 0/1/3/2.

Mutantes esperados: usar la media en vez de la cota inferior; ignorar el fallo
crítico; bucket constante (rompe el reparto).
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from harness.quality.canary import (
    CanaryReport,
    Verdict,
    assign,
    bucket,
    evaluate_plan,
    evaluate_stage,
    wilson_bounds,
)

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "scripts" / "canary.py"


def _load_cli():
    """Carga el CLI como módulo aislado.

    Returns:
        Módulo importado.
    """
    spec = importlib.util.spec_from_file_location("canary_cli_test", CLI)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_wilson_bounds_known_values() -> None:
    """AC-CY1: 0/100 ≈ (0, 0.0362) y 0/0 = (0, 1)."""
    lower, upper = wilson_bounds(0, 100)
    assert lower == pytest.approx(0.0)
    assert upper == pytest.approx(0.0362, abs=0.001)
    assert wilson_bounds(0, 0) == pytest.approx((0.0, 1.0))


def test_insufficient_samples_holds() -> None:
    """AC-CY2: sin muestra suficiente siempre HOLD."""
    result = evaluate_stage(10, 0, max_fail_rate=0.05, min_samples=50)
    assert result.verdict is Verdict.HOLD


def test_critical_failure_rolls_back() -> None:
    """AC-CY3: un fallo crítico revierte aunque la tasa sea baja."""
    result = evaluate_stage(200, 1, max_fail_rate=0.05, min_samples=100, critical_failures=1)
    assert result.verdict is Verdict.ROLLBACK


def test_lower_bound_above_threshold_rolls_back() -> None:
    """AC-CY4: cota inferior por encima del umbral → ROLLBACK."""
    result = evaluate_stage(100, 50, max_fail_rate=0.01, min_samples=100)
    assert result.verdict is Verdict.ROLLBACK


def test_upper_bound_below_threshold_promotes() -> None:
    """AC-CY4: cota superior por debajo del umbral → PROMOTE."""
    result = evaluate_stage(200, 0, max_fail_rate=0.05, min_samples=100)
    assert result.verdict is Verdict.PROMOTE


def test_ambiguous_band_holds() -> None:
    """AC-CY4: entre cotas → HOLD (no se promueve con incertidumbre)."""
    result = evaluate_stage(100, 5, max_fail_rate=0.03, min_samples=100)
    assert result.verdict is Verdict.HOLD


def test_bucket_is_deterministic() -> None:
    """AC-CY5: mismo id → mismo bucket (entre procesos)."""
    assert bucket("sesion-123") == bucket("sesion-123")
    assert 0 <= bucket("sesion-123") < 100


def test_assign_distribution_is_close() -> None:
    """AC-CY5: 10 % sobre 20 000 ids cae en 10 ± 2 puntos."""
    assigned = sum(assign(f"u{i}", 10) for i in range(20_000))
    assert abs(assigned / 20_000 * 100 - 10) < 2.0


def test_plan_stops_at_first_non_promote() -> None:
    """AC-CY6: recorre stages y se detiene al primero que no promueve."""
    report = evaluate_plan(
        stages=(5, 20, 50, 100),
        outcomes={5: (200, 0), 20: (100, 3)},
        max_fail_rate=0.03,
        min_samples=100,
    )
    assert isinstance(report, CanaryReport)
    assert report.decision is Verdict.HOLD
    assert report.next_percent == 20
    assert [item.stage for item in report.evaluations] == [5, 20]


def test_plan_promotes_all_when_clean() -> None:
    """AC-CY6: con todas las etapas limpias, PROMOTE al final."""
    report = evaluate_plan(
        stages=(5, 20),
        outcomes={5: (200, 0), 20: (200, 0)},
        max_fail_rate=0.05,
        min_samples=100,
    )
    assert report.decision is Verdict.PROMOTE
    assert report.next_percent == 100


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (["--samples", "200", "--failures", "0", "--max-fail-rate", "0.05"], 0),
        (["--samples", "100", "--failures", "50", "--max-fail-rate", "0.01"], 1),
        (
            ["--samples", "10", "--failures", "0", "--max-fail-rate", "0.05", "--min-samples", "100"],
            3,
        ),
    ],
)
def test_cli_exit_codes(args: list[str], expected: int, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-CY7: exit 0 promote, 1 rollback, 3 hold."""
    module = _load_cli()
    monkeypatch.setattr(sys, "argv", ["canary.py", *args])
    assert module.main() == expected


def test_cli_bucket_and_json(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """AC-CY7: `--bucket` imprime 0/1; `--json` incluye el veredicto."""
    module = _load_cli()
    monkeypatch.setattr(sys, "argv", ["canary.py", "--bucket", "u1", "--percent", "50"])
    assert module.main() == 0
    assert capsys.readouterr().out.strip() in {"0", "1"}

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "canary.py",
            "--samples",
            "200",
            "--failures",
            "0",
            "--max-fail-rate",
            "0.05",
            "--json",
        ],
    )
    assert module.main() == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["verdict"] == "promote"


def test_cli_usage_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-CY7: sin argumentos → exit 2."""
    module = _load_cli()
    monkeypatch.setattr(sys, "argv", ["canary.py"])
    assert module.main() == 2


@given(st.integers(min_value=0, max_value=300), st.integers(min_value=0, max_value=300))
def test_p3_bounds_are_probabilities(samples: int, failures: int) -> None:
    """P3: cotas en [0,1] y ordenadas (fallos acotados a la muestra)."""
    k = min(failures, samples)
    lower, upper = wilson_bounds(k, samples)
    assert 0.0 <= lower <= upper <= 1.0


@given(
    st.integers(min_value=100, max_value=300),
    st.integers(min_value=0, max_value=50),
    st.integers(min_value=0, max_value=50),
)
def test_p2_more_failures_never_promote(samples: int, k1: int, extra: int) -> None:
    """P2: si con más fallos se promueve, con menos también."""
    first = evaluate_stage(samples, min(k1, samples), 0.05, 100)
    more = evaluate_stage(samples, min(k1 + extra, samples), 0.05, 100)
    if more.verdict is Verdict.PROMOTE:
        assert first.verdict is Verdict.PROMOTE


@given(st.text(min_size=1, max_size=40).filter(lambda s: s.strip()))
def test_p1_bucket_is_stable(unit: str) -> None:
    """P1: el bucket es estable para cualquier id."""
    assert bucket(unit) == bucket(unit)
