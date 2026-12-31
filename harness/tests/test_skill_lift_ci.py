"""Tests del IC95% pareado para skill lift (spec harness-evidence-suite, SP-10)."""

from __future__ import annotations

import pytest

from harness.evals.skill_lift_ci import PairedLiftCI, analyze_pairs


def test_clear_useful_lift() -> None:
    """Todos los pares mejoran con la skill → useful con IC > 0."""
    result = analyze_pairs("mi-skill", [(True, False)] * 20)
    assert isinstance(result, PairedLiftCI)
    assert result.n_pairs == 20
    assert result.delta_pp == pytest.approx(100.0)
    assert (result.ci_low_pp, result.ci_high_pp) == (100.0, 100.0)
    assert result.verdict == "useful"


def test_clear_harmful_lift() -> None:
    """Todos los pares empeoran con la skill → harmful."""
    result = analyze_pairs("mala", [(False, True)] * 10)
    assert result.delta_pp == pytest.approx(-100.0)
    assert result.verdict == "harmful"
    assert result.ci_high_pp < 0.0


def test_noisy_pairs_stay_neutral() -> None:
    """Pares simétricos con ruido → delta 0 y IC cruza cero."""
    pairs = [(True, False)] * 5 + [(False, True)] * 5 + [(False, False)] * 40
    result = analyze_pairs("ruido", pairs)
    assert result.delta_pp == pytest.approx(0.0)
    assert result.ci_low_pp < 0.0 < result.ci_high_pp
    assert result.verdict == "neutral"


def test_both_same_gives_zero_width() -> None:
    """Sin pares discordantes el IC colapsa al delta."""
    pairs = [(True, True)] * 6 + [(False, False)] * 4
    result = analyze_pairs("constante", pairs)
    assert result.delta_pp == pytest.approx(0.0)
    assert result.ci_low_pp == pytest.approx(0.0)
    assert result.ci_high_pp == pytest.approx(0.0)
    assert result.verdict == "neutral"


def test_more_pairs_narrow_interval() -> None:
    """Con el mismo delta, más pares reduce el ancho del IC."""
    small = analyze_pairs("s", [(True, False)] * 2 + [(False, False)] * 8)
    large = analyze_pairs("l", [(True, False)] * 20 + [(False, False)] * 80)
    small_width = small.ci_high_pp - small.ci_low_pp
    large_width = large.ci_high_pp - large.ci_low_pp
    assert small.delta_pp == pytest.approx(large.delta_pp)
    assert large_width < small_width


def test_invalid_inputs_raise() -> None:
    """Rechaza lista vacía, pares no booleanos y z no positivo."""
    with pytest.raises(ValueError):
        analyze_pairs("x", [])
    with pytest.raises(TypeError):
        analyze_pairs("x", [(1, 0)])  # type: ignore[list-item]
    with pytest.raises(ValueError):
        analyze_pairs("x", [(True, False)], z=0.0)


__all__ = []
