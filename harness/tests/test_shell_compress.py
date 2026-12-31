"""Tests del compresor de salida shell (spec shell-output-compressor)."""

from __future__ import annotations

import json

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from harness.quality.shell_compress import CompressedOutput, compress_output


def test_ansi_and_crlf_are_normalized() -> None:
    """ANSI y CRLF se eliminan; salida mas corta que la original."""
    raw = "\x1b[31merror\x1b[0m\r\nok\r\n"
    res = compress_output(raw)
    assert isinstance(res, CompressedOutput)
    assert "\x1b" not in res.text
    assert "\r" not in res.text
    assert res.text == "error\nok"
    assert res.out_chars <= res.raw_chars


def test_duplicate_and_blank_lines_collapse() -> None:
    """Duplicados exactos y blancos consecutivos se colapsan."""
    raw = "warn\nwarn\n\n\nwarn\ndone\n"
    res = compress_output(raw)
    assert res.text.splitlines() == ["warn", "done"]
    assert res.out_lines < res.raw_lines


def test_long_lines_are_clipped() -> None:
    """Linea muy larga se recorta con marca y ahorra chars."""
    raw = "x" * 1000 + "\n"
    res = compress_output(raw, max_line_chars=80)
    assert res.out_chars < res.raw_chars
    assert "..." in res.text
    assert len(res.text) <= 90


def test_max_lines_truncates_with_marker() -> None:
    """Mas de max_lines conserva head/tail y marca explicita."""
    raw = "\n".join(f"line {i}" for i in range(200))
    res = compress_output(raw, max_lines=20)
    assert res.truncated is True
    assert "[TRUNCADO:" in res.text
    assert "lineas omitidas" in res.text
    assert len(res.text.splitlines()) <= 21


def test_json_is_minified_when_shorter() -> None:
    """JSON valido se minifica si reduce chars."""
    payload = {"b": [1, 2, 3], "a": {"x": "y" * 20}}
    raw = json.dumps(payload, indent=4)
    res = compress_output(raw)
    assert res.kind == "json"
    assert "\n" not in res.text
    assert json.loads(res.text) == payload
    assert res.out_chars < res.raw_chars


def test_never_worse_on_small_text() -> None:
    """Si no reduce, devuelve original con kind raw y saved 0."""
    raw = "ok"
    res = compress_output(raw)
    assert res.text == raw
    assert res.kind == "raw"
    assert res.saved_pct == pytest.approx(0.0)
    assert res.truncated is False


def test_saved_pct_and_estimated_tokens() -> None:
    """Formulas de ahorro y tokens (chars // 4)."""
    raw = ("same line\n" * 40)
    res = compress_output(raw)
    expected_pct = round((1 - res.out_chars / res.raw_chars) * 100, 1)
    assert res.saved_pct == expected_pct
    assert res.estimated_tokens_before == res.raw_chars // 4
    assert res.estimated_tokens_after == res.out_chars // 4


def test_empty_input() -> None:
    """Texto vacio no falla y reporta ceros."""
    res = compress_output("")
    assert res.text == ""
    assert res.raw_chars == 0
    assert res.out_chars == 0
    assert res.saved_pct == pytest.approx(0.0)


def test_deterministic_and_idempotent_synthetic() -> None:
    """Misma entrada -> misma salida; recomprimir no crece."""
    raw = "\n".join(["a", "a", "", "b" * 300, "c"] * 5)
    first = compress_output(raw, max_lines=12, max_chars=500)
    second = compress_output(raw, max_lines=12, max_chars=500)
    again = compress_output(first.text, max_lines=12, max_chars=500)
    assert first == second
    assert again.out_chars <= first.out_chars


@given(st.text(max_size=300), st.integers(1, 20), st.integers(80, 800))
@settings(max_examples=30, deadline=None)
def test_pbt_never_worse_determinista(
    text: str, max_lines: int, max_chars: int
) -> None:
    """PBT: out <= raw, deterministico, formulas consistentes."""
    first = compress_output(text, max_lines=max_lines, max_chars=max_chars)
    second = compress_output(text, max_lines=max_lines, max_chars=max_chars)
    assert first == second
    assert first.out_chars == len(first.text) <= len(text)
    assert first.raw_chars == len(text)
    assert 0.0 <= first.saved_pct <= 100.0
    assert first.estimated_tokens_before == len(text) // 4
    assert first.estimated_tokens_after == len(first.text) // 4


@given(st.integers(1, 30), st.integers(10, 200))
@settings(max_examples=25, deadline=None)
def test_pbt_presupuesto_de_lineas(max_lines: int, n_lines: int) -> None:
    """PBT: la salida respeta max_lines (+1 por marca de truncado)."""
    raw = "\n".join(f"row-{i}" for i in range(n_lines))
    res = compress_output(raw, max_lines=max_lines)
    assert res.out_chars <= res.raw_chars
    if res.kind != "raw":
        assert len(res.text.splitlines()) <= max_lines + 1
    if n_lines > max_lines and res.kind != "raw":
        assert res.truncated is True
        assert "[TRUNCADO:" in res.text


def test_truncated_flag_false_sin_recorte() -> None:
    """Texto corto no se marca como truncado."""
    res = compress_output("alpha\nbeta\ngamma\n", max_lines=10)
    assert res.truncated is False
    assert "[TRUNCADO:" not in res.text
