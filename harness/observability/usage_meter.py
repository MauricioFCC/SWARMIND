"""usage_meter.py — medición real de tokens y routing basado en consumo (SP-08).

WHAT: registra consumo REAL reportado por el proveedor (input/output tokens,
coste, estimación previa) por modelo y enruta candidatos con la media medida.

WHY: estimar tokens por caracteres introduce sesgo; el routing debe medirse
con el consumo observado (arXiv:2605.23950, 2607.12227).

WHERE: research ``docs/research/frontier-2026-12-18-harness-evidence.md``;
spec ``docs/specs/harness-evidence-suite.md``.

Complejidad: O(1) por evento; O(|modelos|) por consulta.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class UsageEvent:
    """Consumo observado de una llamada al modelo.

    Args:
        provider: Proveedor (p. ej. ``opencode-go``).
        model: Modelo (p. ej. ``deepseek``).
        input_tokens: Tokens de entrada reportados.
        output_tokens: Tokens de salida reportados.
        cost_usd: Coste reportado (>=0).
        estimated_tokens: Estimación previa (0 si no se estimó).
    """

    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float = 0.0
    estimated_tokens: int = 0

    def __post_init__(self) -> None:
        """Valida modelo y contadores no negativos."""
        if not self.provider.strip() or not self.model.strip():
            raise ValueError("UsageEvent requiere provider y model")
        if min(self.input_tokens, self.output_tokens, self.estimated_tokens) < 0 or self.cost_usd < 0:
            raise ValueError("UsageEvent no admite valores negativos")

    @property
    def total_tokens(self) -> int:
        """Tokens totales reportados.

        Returns:
            input + output.
        """
        return self.input_tokens + self.output_tokens

    @property
    def key(self) -> str:
        """Clave ``provider/model``.

        Returns:
            Identificador del modelo.
        """
        return f"{self.provider}/{self.model}"


@dataclass(frozen=True)
class ModelUsage:
    """Estadísticas agregadas de un modelo.

    Args:
        calls: Llamadas registradas.
        input_tokens: Suma de tokens de entrada.
        output_tokens: Suma de tokens de salida.
        cost_usd: Coste acumulado.
        estimated_tokens: Suma de estimaciones.
    """

    calls: int
    input_tokens: int
    output_tokens: int
    cost_usd: float
    estimated_tokens: int

    @property
    def total_tokens(self) -> int:
        """Tokens totales consumidos.

        Returns:
            input + output.
        """
        return self.input_tokens + self.output_tokens

    @property
    def mean_tokens(self) -> float:
        """Media de tokens totales por llamada.

        Returns:
            Media (0.0 si no hay llamadas).
        """
        return self.total_tokens / self.calls if self.calls else 0.0

    @property
    def mean_cost(self) -> float:
        """Media de coste por llamada.

        Returns:
            Media en USD (0.0 si no hay llamadas).
        """
        return self.cost_usd / self.calls if self.calls else 0.0


def _aggregate(events: Sequence[UsageEvent]) -> ModelUsage:
    """Agrega una secuencia de eventos de un mismo modelo.

    Args:
        events: Eventos del modelo.

    Returns:
        ``ModelUsage`` agregado.
    """
    return ModelUsage(
        calls=len(events),
        input_tokens=sum(event.input_tokens for event in events),
        output_tokens=sum(event.output_tokens for event in events),
        cost_usd=round(sum(event.cost_usd for event in events), 8),
        estimated_tokens=sum(event.estimated_tokens for event in events),
    )


class UsageMeter:
    """Registro de consumo real y router basado en mediciones."""

    def __init__(self) -> None:
        """Inicializa el medidor vacío."""
        self._events: list[UsageEvent] = []

    def record(self, event: UsageEvent) -> None:
        """Registra un evento de consumo.

        Args:
            event: Consumo observado.
        """
        self._events.append(event)

    def totals(self) -> ModelUsage:
        """Agregado de todos los eventos.

        Returns:
            ``ModelUsage`` global.
        """
        return _aggregate(self._events)

    def per_model(self) -> dict[str, ModelUsage]:
        """Agregado por clave ``provider/model``.

        Returns:
            Dict ordenado clave -> ``ModelUsage``.
        """
        grouped: dict[str, list[UsageEvent]] = {}
        for event in self._events:
            grouped.setdefault(event.key, []).append(event)
        return {key: _aggregate(items) for key, items in sorted(grouped.items())}

    def calibration_ratio(self) -> float:
        """Relación tokens reales / estimados.

        Returns:
            Ratio redondeado; 0.0 si no hay estimaciones.
        """
        totals = self.totals()
        if totals.estimated_tokens <= 0:
            return 0.0
        return round(totals.total_tokens / totals.estimated_tokens, 6)

    def route(self, candidates: Sequence[str], *, budget_tokens: int) -> str | None:
        """Elige modelo por consumo medido y presupuesto.

        Prefiere el modelo medido con menor coste medio cuyo consumo medio
        quepa en ``budget_tokens``. Si no hay mediciones, explora el primer
        candidato sin medir. Si todos los medidos exceden el presupuesto y no
        hay candidatos sin medir, devuelve ``None``.

        Args:
            candidates: Claves ``provider/model``.
            budget_tokens: Presupuesto de tokens por llamada (>=0).

        Returns:
            Clave elegida o ``None``.
        """
        if budget_tokens <= 0 or not candidates:
            return None
        stats = self.per_model()
        measured = [key for key in candidates if key in stats and stats[key].mean_tokens <= budget_tokens]
        if measured:
            return min(measured, key=lambda key: (stats[key].mean_cost, stats[key].mean_tokens, key))
        unmeasured = [key for key in candidates if key not in stats]
        return unmeasured[0] if unmeasured else None

    def report(self) -> dict[str, object]:
        """Resumen serializable del medidor.

        Returns:
            Dict con totales, modelos y ratio de calibración.
        """
        totals = self.totals()
        return {
            "events": totals.calls,
            "total_tokens": totals.total_tokens,
            "cost_usd": totals.cost_usd,
            "calibration_ratio": self.calibration_ratio(),
            "models": {
                key: {
                    "calls": usage.calls,
                    "mean_tokens": round(usage.mean_tokens, 4),
                    "mean_cost": round(usage.mean_cost, 8),
                }
                for key, usage in self.per_model().items()
            },
        }


__all__ = ["ModelUsage", "UsageEvent", "UsageMeter"]
