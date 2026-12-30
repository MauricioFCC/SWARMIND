"""Tests de O(.) y formulas matematicas aplicadas a los principios universales."""

from __future__ import annotations

import ast
import math
import re
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from harness.quality import principle_metrics as pm

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / ".opencode" / "core"
BASE = CORE / "base_principles.md"
MIN = CORE / "base_principles.min.md"
FULL = CORE / "base_principles_full.md"


def _n1_block(text: str) -> str:
    """Extrae el primer bloque cercado N1 de un archivo de principios."""
    start = text.find("```md") + len("```md")
    end = text.find("```", start)
    assert start >= len("```md") and end != -1
    return text[start:end]


def test_n1_base_min_contienen_o_metric_y_presupuesto() -> None:
    """N1 declara O(.) medido en CPD, conserva 52 codigos y <=4500 chars."""
    for path in (BASE, MIN):
        text = path.read_text(encoding="utf-8")
        block = _n1_block(text)
        line = next(l for l in block.splitlines() if l.startswith("CPD:"))
        assert "O(·)" in line and "medido" in line
        lines = [l for l in block.splitlines() if l.strip()]
        assert len(lines) == 52 and len(block.strip()) <= 4500


def test_principios_v430_sincronizados() -> None:
    """Base, min y full declaran la misma version 4.3.0."""
    for path in (BASE, MIN, FULL):
        text = path.read_text(encoding="utf-8")
        assert "version: 4.3.0" in text, path.name


def test_n2_catalogo_y_mapeo_a_principios() -> None:
    """N2 define O(.) y las formulas clave con su principio responsable."""
    text = BASE.read_text(encoding="utf-8")
    for token in (
        "METRICAS Y FORMULAS UNIVERSALES", "O(·)", "R(N)", "Amdahl", "Little",
        "Shannon", "Beta", "Riesgo", "ALE", "MS", "EDV", "CPD", "TST", "SEG",
        "TKN", "FDE", "LBM",
    ):
        assert token in text, token


def test_n3_amplia_formulas_y_limites() -> None:
    """N3 detalla unidades, ejemplos y limites de medicion."""
    text = FULL.read_text(encoding="utf-8")
    for token in ("METRICAS", "O(·)", "unidades", "medicion", "no reemplaza"):
        assert token in text, token


def test_scaling_ratio_y_linearidad() -> None:
    """R(N)=T(2N)/T(N): ~2 lineal, ~4 cuadratico; umbral 2.5."""
    assert pm.scaling_ratio(1.0, 2.0) == pytest.approx(2.0)
    assert pm.scaling_ratio(1.0, 4.0) == pytest.approx(4.0)
    assert pm.is_linear_scaling(2.0) is True
    assert pm.is_linear_scaling(4.0) is False
    with pytest.raises(ValueError):
        pm.scaling_ratio(0.0, 1.0)
    with pytest.raises(ValueError):
        pm.is_linear_scaling(-1.0)


def test_amdahl_y_little() -> None:
    """Amdahl S(N)=1/((1-p)+p/N) y Little L=lambda*W con validacion."""
    assert pm.amdahl_speedup(0.5, 2) == pytest.approx(4 / 3)
    assert pm.amdahl_speedup(1.0, 4) == pytest.approx(4.0)
    assert pm.amdahl_speedup(0.0, 4) == pytest.approx(1.0)
    assert pm.little_law_wip(5.0, 2.0) == pytest.approx(10.0)
    with pytest.raises(ValueError):
        pm.amdahl_speedup(1.2, 4)
    with pytest.raises(ValueError):
        pm.little_law_wip(-1.0, 2.0)


def test_fiabilidad_serie_paralelo_y_riesgo() -> None:
    """Fiabilidad serie/paralelo, riesgo P*I y ALE ARO*SLE."""
    assert pm.series_reliability([0.9, 0.8]) == pytest.approx(0.72)
    assert pm.series_reliability([]) == pytest.approx(1.0)
    assert pm.parallel_reliability([0.9, 0.8]) == pytest.approx(0.98)
    assert pm.parallel_reliability([]) == pytest.approx(0.0)
    assert pm.risk_score(0.2, 0.8) == pytest.approx(0.16)
    assert pm.annualized_loss_expectancy(2.0, 1000.0) == pytest.approx(2000.0)
    with pytest.raises(ValueError):
        pm.series_reliability([1.1])
    with pytest.raises(ValueError):
        pm.risk_score(-0.1, 0.5)


def test_calidad_entropia_y_complejidad() -> None:
    """MS, deteccion binomial, Shannon, McCabe y coste efectivo."""
    assert pm.mutation_score(8, 10) == pytest.approx(0.8)
    assert pm.mutation_score(8, 10, equivalent=2) == pytest.approx(1.0)
    assert pm.detection_probability(0.5, 2) == pytest.approx(0.75)
    assert pm.shannon_entropy([0.5, 0.5]) == pytest.approx(1.0)
    assert pm.shannon_entropy([1.0, 0.0]) == pytest.approx(0.0)
    assert pm.cyclomatic_complexity(9, 8, 1) == 3
    cost = pm.effective_token_cost(1000, 0.5, 0.001, 500, 0.002)
    assert cost == pytest.approx(1.5)
    with pytest.raises(ValueError):
        pm.mutation_score(11, 10)


def test_roi_pareto_y_beta_posterior() -> None:
    """ROI, criterio Pareto y media posterior Beta-Bernoulli."""
    assert pm.return_on_investment(150.0, 100.0) == pytest.approx(0.5)
    assert pm.pareto_improves(1.0, 2.0, 10.0, 9.0) is True
    assert pm.pareto_improves(1.0, 1.0, 10.0, 9.0) is False
    assert pm.pareto_improves(1.0, 2.0, 10.0, 10.0) is False
    assert pm.beta_posterior_mean(1, 1) == pytest.approx(0.5)
    assert pm.beta_posterior_mean(8, 2, 1.0, 1.0) == pytest.approx(0.75)
    with pytest.raises(ValueError):
        pm.return_on_investment(10.0, 0.0)
    with pytest.raises(ValueError):
        pm.beta_posterior_mean(-1, 0)


@settings(max_examples=25, deadline=None, database=None)
@given(st.floats(0, 1, allow_nan=False), st.floats(1.0, 64.0, allow_nan=False))
def test_pbt_amdahl_acotado(p: float, processors: float) -> None:
    """Amdahl: 1 <= S(N) <= N y S(N) <= 1/(1-p) si p<1."""
    speedup = pm.amdahl_speedup(p, processors)
    assert 1.0 - 1e-9 <= speedup <= processors + 1e-9
    if p < 1.0:
        assert speedup <= 1.0 / (1.0 - p) + 1e-9


@settings(max_examples=25, deadline=None, database=None)
@given(st.lists(st.floats(0.0, 1.0, allow_nan=False), min_size=1, max_size=6))
def test_pbt_fiabilidad_en_rango(values: list[float]) -> None:
    """Fiabilidad serie/paralelo quedan en [0,1]; serie <= min; paralelo >= max."""
    series = pm.series_reliability(values)
    parallel = pm.parallel_reliability(values)
    assert 0.0 <= series <= min(values) + 1e-9
    assert max(values) - 1e-9 <= parallel <= 1.0


@settings(max_examples=25, deadline=None, database=None)
@given(st.floats(0.0, 1.0, allow_nan=False))
def test_pbt_entropia_binaria(p: float) -> None:
    """Entropia Shannon binaria en [0,1] bits, simetrica y maxima en 0.5."""
    h = pm.shannon_entropy([p, 1.0 - p])
    assert 0.0 <= h <= 1.0
    assert h <= pm.shannon_entropy([0.5, 0.5]) + 1e-9
    assert math.isfinite(h)


def test_pbt_deteccion_probabilidad_crece() -> None:
    """Mas pruebas independientes no reducen la probabilidad de detectar."""
    assert pm.detection_probability(0.1, 10) >= pm.detection_probability(0.1, 5)
    assert pm.detection_probability(0.0, 5) == pytest.approx(0.0)
    assert re.fullmatch(r"\d+\.\d+", f"{pm.detection_probability(0.5, 3):.2f}")


def test_effective_doubling_ratio_y_gate_comparten_formula() -> None:
    """El gate N/2N/4N y principle_metrics comparten ratio efectivo."""
    from scripts import check_complexity as gate

    assert pm.effective_doubling_ratio([1.0, 2.0, 4.0, 8.0]) == pytest.approx(2.0)
    assert pm.effective_doubling_ratio([1.0, 4.0, 16.0, 64.0]) == pytest.approx(4.0)
    assert pm.effective_doubling_ratio([3.0]) == pytest.approx(1.0)
    assert math.isinf(pm.effective_doubling_ratio([0.0, 1.0]))
    assert gate._effective_ratio([1.0, 2.0, 4.0, 8.0]) == pytest.approx(2.0)
    with pytest.raises(ValueError):
        pm.effective_doubling_ratio([1.0, 2.0], [1.0])


def test_modulo_solo_stdlib() -> None:
    """La restriccion stdlib puro se verifica sobre imports del modulo."""
    source = Path(pm.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module.split(".", 1)[0])
    assert modules <= set(sys.stdlib_module_names) | {"__future__"}, modules


def test_docs_principios_mantienen_limites_honestos() -> None:
    """N2/N3 conservan [UNVERIFIED], N/2N/4N y stdlib/benchmark."""
    base = BASE.read_text(encoding="utf-8")
    full = FULL.read_text(encoding="utf-8")
    assert "[UNVERIFIED]" in base and "N/2N/4N" in base
    assert "no reemplaza" in full and "Unidades y supuestos" in full
    assert "effective_doubling_ratio" in Path("scripts/check_complexity.py").read_text(
        encoding="utf-8"
    )


@settings(max_examples=20, deadline=None, database=None)
@given(st.floats(1.0, 10.0, allow_nan=False), st.integers(2, 4))
def test_pbt_ratio_geometrico(rate: float, count: int) -> None:
    """Escala geometrica rate**i da ratio por duplicacion = rate."""
    times = [rate**index for index in range(count)]
    assert pm.effective_doubling_ratio(times) == pytest.approx(rate, rel=1e-9)
