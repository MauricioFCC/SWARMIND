"""Tests de los helpers canónicos de entorno en ``harness.common`` (SP-14).

Contratos: default en ausente/vacío/espacios, parseo válido, warning y
default en inválido, PBT de no-excepción y ausencia de copias privadas en
los cinco módulos consumidores.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from harness.common import env_float, env_int

ROOT = Path(__file__).resolve().parent.parent.parent
_ENV_INT = "SWARMIND_TEST_COMMON_ENV_INT"
_ENV_FLOAT = "SWARMIND_TEST_COMMON_ENV_FLOAT"
_ALPHABET = "0123456789 .-+eExyz\t"
_CONSUMIDORES = (
    "harness/model_router/backend_config.py",
    "harness/model_router/request_governor.py",
    "harness/evolve_loop/library_drift.py",
    "harness/model_router/local_first.py",
    "harness/observability/harness_health.py",
)


@pytest.mark.parametrize("raw", [None, "", "   ", "\t\n"])
def test_env_int_default_cuando_falta_o_vacio(
    monkeypatch: pytest.MonkeyPatch, raw: str | None
) -> None:
    """Variable ausente, vacía o en blanco devuelve el default."""
    if raw is None:
        monkeypatch.delenv(_ENV_INT, raising=False)
    else:
        monkeypatch.setenv(_ENV_INT, raw)
    assert env_int(_ENV_INT, 7) == 7


@pytest.mark.parametrize("raw", [None, "", "  "])
def test_env_float_default_cuando_falta_o_vacio(
    monkeypatch: pytest.MonkeyPatch, raw: str | None
) -> None:
    """Variable ausente, vacía o en blanco devuelve el default float."""
    if raw is None:
        monkeypatch.delenv(_ENV_FLOAT, raising=False)
    else:
        monkeypatch.setenv(_ENV_FLOAT, raw)
    assert env_float(_ENV_FLOAT, 1.5) == pytest.approx(1.5)


@pytest.mark.parametrize(("raw", "expected"), [("42", 42), (" -7 ", -7), ("+3", 3)])
def test_env_int_parsea_validos(
    monkeypatch: pytest.MonkeyPatch, raw: str, expected: int
) -> None:
    """Valores enteros válidos se parsean tal cual."""
    monkeypatch.setenv(_ENV_INT, raw)
    assert env_int(_ENV_INT, 0) == expected


@pytest.mark.parametrize(
    ("raw", "expected"), [("0.25", 0.25), (" 2.5 ", 2.5), ("-1e3", -1000.0)]
)
def test_env_float_parsea_validos(
    monkeypatch: pytest.MonkeyPatch, raw: str, expected: float
) -> None:
    """Valores flotantes válidos se parsean (incluye notación científica)."""
    monkeypatch.setenv(_ENV_FLOAT, raw)
    assert env_float(_ENV_FLOAT, 0.0) == pytest.approx(expected)


def test_env_int_invalido_default_y_warning(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Un entero inválido cae al default y emite warning con source/name."""
    monkeypatch.setenv(_ENV_INT, "no-numero")
    log = logging.getLogger("test.common_env")
    with caplog.at_level("WARNING", logger="test.common_env"):
        assert env_int(_ENV_INT, 9, source="modulo_x", log=log) == 9
    records = [r for r in caplog.records if r.name == "test.common_env"]
    assert len(records) == 1
    assert "modulo_x" in records[0].getMessage()
    assert _ENV_INT in records[0].getMessage()


def test_env_float_invalido_default_y_warning(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Un flotante inválido cae al default y emite warning."""
    monkeypatch.setenv(_ENV_FLOAT, "x.y")
    with caplog.at_level("WARNING"):
        assert env_float(_ENV_FLOAT, 0.5, source="modulo_y") == pytest.approx(0.5)
    assert any(record.levelname == "WARNING" for record in caplog.records)


@given(
    st.text(alphabet=_ALPHABET, max_size=16),
    st.integers(min_value=-10000, max_value=10000),
)
def test_pbt_env_int_nunca_lanza(raw: str, default: int) -> None:
    """PBT: cualquier texto de entorno devuelve int o default, sin lanzar."""
    os.environ[_ENV_INT] = raw
    try:
        result = env_int(_ENV_INT, default)
        assert isinstance(result, int)
    finally:
        del os.environ[_ENV_INT]


@given(
    st.text(alphabet=_ALPHABET, max_size=16),
    st.floats(min_value=-1e6, max_value=1e6),
)
def test_pbt_env_float_nunca_lanza(raw: str, default: float) -> None:
    """PBT: cualquier texto de entorno devuelve float o default, sin lanzar."""
    os.environ[_ENV_FLOAT] = raw
    try:
        result = env_float(_ENV_FLOAT, default)
        assert isinstance(result, float)
    finally:
        del os.environ[_ENV_FLOAT]


def test_modulos_consumidores_sin_copias_privadas() -> None:
    """Los 5 módulos usan el helper común y no redefinen _env_int/_env_float."""
    for rel in _CONSUMIDORES:
        text = (ROOT / rel).read_text(encoding="utf-8-sig")
        assert "def _env_int(" not in text, rel
        assert "def _env_float(" not in text, rel
