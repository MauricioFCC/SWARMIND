"""Formateo de estados y metricas del panel de salud (SP-19).

WHAT: helpers puros para traducir booleanos opcionales a ``pass``/``fail``/
``unknown`` y formatear tasas/campos opcionales mostrando ``unknown`` cuando no
hay datos. WHY: mantener ``harness_health.py`` <= 500 lineas y separar el
formateo de la logica de gates (SRP). WHERE: los consume
``harness.observability.harness_health``.
"""

from __future__ import annotations

from typing import Literal

#: Estado de un gate individual (``unknown`` = sin datos, no fallo).
GateStatus = Literal["pass", "fail", "unknown"]


def status_from_bool(ok: bool | None) -> GateStatus:
    """Traduce un booleano opcional de gate a ``pass``/``fail``/``unknown``.

    Args:
        ok: Resultado del gate, o ``None`` si no hay datos.

    Returns:
        ``"unknown"`` con ``None``; ``"pass"`` o ``"fail"`` en otro caso.
    """
    if ok is None:
        return "unknown"
    return "pass" if ok else "fail"


def fmt_rate(value: float | None) -> str:
    """Formatea una tasa opcional con 2 decimales o ``unknown``.

    Args:
        value: Tasa en ``[0, 1]`` o ``None`` sin datos.

    Returns:
        Cadena formateada (``"unknown"`` si no hay datos).
    """
    return "unknown" if value is None else f"{value:.2f}"


def fmt_field(value: object | None) -> str:
    """Formatea un campo escalar opcional o ``unknown`` si no hay datos.

    Args:
        value: Valor escalar o ``None``.

    Returns:
        Cadena del valor o ``"unknown"``.
    """
    return "unknown" if value is None else str(value)


__all__ = ["GateStatus", "fmt_field", "fmt_rate", "status_from_bool"]
