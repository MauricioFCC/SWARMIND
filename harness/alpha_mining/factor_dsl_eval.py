"""Evaluador numpy total del DSL de factores de alpha.

Submodulo de ``factor_dsl.py`` (SP-18): ``evaluate`` y el dispatch de
operadores con sus helpers numericos rolling/cross-seccionales.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np
from numpy.typing import NDArray

from .factor_dsl_types import EPS, Expr, Field, Operator
from .rolling_rank import ts_corr as _ts_corr
from .rolling_rank import ts_rank as _ts_rank


def evaluate(
    expr: Expr, panel: Mapping[Field, NDArray[np.float64]]
) -> NDArray[np.float64]:
    """Evalua el AST sobre un panel (T, N): **total**, nunca excepciones runtime.

    Ceros, negativos, NaN y division por cero producen NaN/valores finitos,
    jamas crash (Hubble: "zero runtime crashes"). La UNICA excepcion es un
    campo hoja ausente del panel (error de configuracion, legible).

    Args:
        expr: AST validado del factor.
        panel: Mapping Field -> ndarray (T, N).

    Returns:
        ndarray float64 (T, N) con los valores del factor.

    Raises:
        ValueError: Si falta una columna hoja del panel (WHAT+WHY+WHERE).
    """
    if expr.op is None:
        return _eval_leaf(expr, panel)
    args = [evaluate(child, panel) for child in expr.children]
    with np.errstate(all="ignore"):
        return _apply_op(expr.op, args, expr.window)


def _eval_leaf(
    expr: Expr, panel: Mapping[Field, NDArray[np.float64]]
) -> NDArray[np.float64]:
    """Resuelve una hoja del AST contra el panel.

    Args:
        expr: Hoja del AST (``op`` es None).
        panel: Mapping Field -> ndarray (T, N).

    Returns:
        ndarray float64 (T, N) del campo hoja.

    Raises:
        ValueError: Si la columna hoja falta en el panel.
    """
    field = expr.field
    if field is None or field not in panel:
        available = ", ".join(sorted(f.value for f in panel))
        raise ValueError(
            f"WHAT: campo '{field.value if field else None}' ausente en el "
            f"panel (disponibles: {available}). WHY: toda hoja del AST "
            "debe existir. WHERE: evaluate."
        )
    return np.asarray(panel[field], dtype=float)


def _apply_op(op: Operator, args: list[NDArray[np.float64]], window: int | None) -> NDArray[np.float64]:
    """Dispatch del evaluador por operador (total por construccion)."""
    win = int(window or 0)
    windowed = _apply_windowed(op, args, win)
    if windowed is not None:
        return windowed
    binary = _apply_binary(op, args)
    if binary is not None:
        return binary
    if op is Operator.RANK:
        return _cs_rank(args[0])
    if op is Operator.SCALE:
        return _scale(args[0])
    if op is Operator.SIGN:
        return np.sign(args[0])
    if op is Operator.ABS:
        return np.abs(args[0])
    if op is Operator.LOG:
        return np.sign(args[0]) * np.log1p(np.abs(args[0]))
    raise ValueError(  # pragma: no cover - registro cerrado ya validado
        f"WHAT: operador '{op.value}' sin implementacion. WHY: registro DSL "
        "cerrado. WHERE: _apply_op."
    )


def _apply_windowed(
    op: Operator, args: list[NDArray[np.float64]], window: int
) -> NDArray[np.float64] | None:
    """Despacha operadores con ventana temporal; None si no aplica.

    Args:
        op: Operador del DSL.
        args: Argumentos ya evaluados.
        window: Ventana entera (0 si no se indico).

    Returns:
        Resultado del operador o None si no es windowed.
    """
    if op is Operator.TS_RANK:
        return _ts_rank(args[0], window)
    if op is Operator.TS_MEAN:
        return _rolling(args[0], window, np.mean)
    if op is Operator.TS_STD:
        return _rolling(args[0], window, _std_roll)
    if op is Operator.TS_MAX:
        return _rolling(args[0], window, np.max)
    if op is Operator.TS_MIN:
        return _rolling(args[0], window, np.min)
    if op is Operator.DELTA:
        return _delta(args[0], window)
    if op is Operator.ZSCORE:
        return _zscore(args[0], window)
    if op is Operator.TS_CORR:
        return _ts_corr(args[0], args[1], window)
    return None


def _apply_binary(
    op: Operator, args: list[NDArray[np.float64]]
) -> NDArray[np.float64] | None:
    """Despacha operadores binarios; None si el operador no es binario.

    Args:
        op: Operador del DSL.
        args: Argumentos ya evaluados.

    Returns:
        Resultado del operador o None si no es binario.
    """
    if op is Operator.ADD:
        return args[0] + args[1]
    if op is Operator.SUB:
        return args[0] - args[1]
    if op is Operator.MUL:
        return args[0] * args[1]
    if op is Operator.DIV:
        return np.where(args[1] == 0, np.nan, args[0] / args[1])
    return None


def _cs_rank(x: NDArray[np.float64]) -> NDArray[np.float64]:
    """Rank cross-seccional por fila sobre valores finitos, normalizado [0, 1]."""
    out = np.full(x.shape, np.nan)
    for row_index, row in enumerate(x):
        finite = np.isfinite(row)
        count = int(finite.sum())
        if count < 2:
            continue
        values = row[finite]
        order = np.argsort(values, kind="stable")
        ranks = np.empty(count, dtype=float)
        ranks[order] = np.arange(count, dtype=float)
        out[row_index, finite] = ranks / (count - 1)
    return out


def _rolling(
    x: NDArray[np.float64], window: int, fn: Any
) -> NDArray[np.float64]:
    """Reduccion rolling con ``fn(wins, axis=-1)`` (NaN propaga)."""
    out = np.full(x.shape, np.nan)
    if x.shape[0] >= window:
        wins = np.lib.stride_tricks.sliding_window_view(x, window, axis=0)
        out[window - 1 :] = fn(wins, axis=-1)
    return out


def _std_roll(wins: NDArray[np.float64], axis: int = -1) -> NDArray[np.float64]:
    """Desviacion estandar poblacional de las ventanas rolling (ddof=0)."""
    return np.std(wins, axis=axis)


def _delta(x: NDArray[np.float64], window: int) -> NDArray[np.float64]:
    """x[t] - x[t-window] con las primeras ``window`` filas en NaN."""
    out = np.full(x.shape, np.nan)
    if x.shape[0] > window:
        out[window:] = x[window:] - x[:-window]
    return out


def _zscore(x: NDArray[np.float64], window: int) -> NDArray[np.float64]:
    """(x - media) / std rolling; std ~ 0 -> 0.0 (constante, no division)."""
    mean = _rolling(x, window, np.mean)
    std = _rolling(x, window, _std_roll)
    safe = np.where(std < EPS, 1.0, std)
    values = (x - mean) / safe
    return np.where(std < EPS, 0.0, values)


def _scale(x: NDArray[np.float64]) -> NDArray[np.float64]:
    """Normaliza cada fila por su suma de valores absolutos (|s| ~ 0 -> NaN)."""
    totals = np.sum(np.abs(x), axis=1, keepdims=True)
    safe = np.where(np.abs(totals) < EPS, 1.0, totals)
    return np.where(np.abs(totals) < EPS, np.nan, x / safe)
