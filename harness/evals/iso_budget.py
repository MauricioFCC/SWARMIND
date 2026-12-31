"""iso_budget.py — comparación de brazos con presupuesto idéntico (SP-03).

WHAT: asigna a cada brazo el MISMO presupuesto (tokens, tool calls, coste) y
compara resultados solo si ambos brazos respetaron el límite.

WHY: sin iso-presupuesto una mejora de pass rate puede venir de gastar más;
la comparación no sería causal (arXiv:2607.12227).

WHERE: research ``docs/research/frontier-2026-12-18-harness-evidence.md``;
spec ``docs/specs/harness-evidence-suite.md``.

Complejidad: O(1) por cargo; O(|brazos|) memoria.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Budget:
    """Límite de recursos por brazo.

    Args:
        max_tokens: Techo de tokens (>=0).
        max_tool_calls: Techo de llamadas a herramientas (>=0).
        max_cost_usd: Techo de coste en USD (>=0).
    """

    max_tokens: int
    max_tool_calls: int
    max_cost_usd: float = 0.0

    def __post_init__(self) -> None:
        """Valida límites no negativos."""
        if self.max_tokens < 0 or self.max_tool_calls < 0 or self.max_cost_usd < 0:
            raise ValueError("Budget no admite valores negativos")


@dataclass(frozen=True)
class BudgetSpend:
    """Consumo acumulado de un brazo.

    Args:
        tokens: Tokens consumidos.
        tool_calls: Llamadas a herramientas consumidas.
        cost_usd: Coste acumulado.
    """

    tokens: int = 0
    tool_calls: int = 0
    cost_usd: float = 0.0


class BudgetExceeded(RuntimeError):
    """Se intentó consumir por encima del presupuesto asignado."""


def fits(budget: Budget, spend: BudgetSpend) -> bool:
    """Indica si el consumo cabe en el presupuesto.

    Args:
        budget: Límite.
        spend: Consumo.

    Returns:
        True si todos los ejes están dentro del límite.
    """
    return (
        spend.tokens <= budget.max_tokens
        and spend.tool_calls <= budget.max_tool_calls
        and spend.cost_usd <= budget.max_cost_usd
    )


def remaining(budget: Budget, spend: BudgetSpend) -> Budget:
    """Presupuesto restante (acotado a cero).

    Args:
        budget: Límite.
        spend: Consumo.

    Returns:
        Nuevo ``Budget`` con lo que queda.
    """
    return Budget(
        max_tokens=max(0, budget.max_tokens - spend.tokens),
        max_tool_calls=max(0, budget.max_tool_calls - spend.tool_calls),
        max_cost_usd=max(0.0, budget.max_cost_usd - spend.cost_usd),
    )


def allocate_iso(names: Sequence[str], budget: Budget) -> dict[str, Budget]:
    """Asigna el mismo presupuesto a cada brazo.

    Args:
        names: Nombres de brazos (no vacío).
        budget: Presupuesto común.

    Returns:
        Dict nombre -> presupuesto idéntico.

    Raises:
        ValueError: Si ``names`` está vacío.
    """
    if not names:
        raise ValueError("allocate_iso requiere al menos un brazo")
    return {name: budget for name in names}


class BudgetMeter:
    """Contador de consumo que nunca permite sobrepasar el presupuesto."""

    def __init__(self, budget: Budget) -> None:
        """Inicializa el medidor.

        Args:
            budget: Presupuesto asignado al brazo.
        """
        self._budget = budget
        self._spend = BudgetSpend()

    @property
    def spend(self) -> BudgetSpend:
        """Consumo acumulado actual.

        Returns:
            ``BudgetSpend`` inmutable.
        """
        return self._spend

    def remaining(self) -> Budget:
        """Presupuesto restante.

        Returns:
            ``Budget`` restante.
        """
        return remaining(self._budget, self._spend)

    def charge(self, *, tokens: int = 0, tool_calls: int = 0, cost_usd: float = 0.0) -> BudgetSpend:
        """Carga consumo y falla si excede el presupuesto.

        Args:
            tokens: Tokens a cargar (>=0).
            tool_calls: Tool calls a cargar (>=0).
            cost_usd: Coste a cargar (>=0).

        Returns:
            Consumo acumulado tras el cargo.

        Raises:
            ValueError: Si algún cargo es negativo.
            BudgetExceeded: Si el consumo excedería el límite.
        """
        if tokens < 0 or tool_calls < 0 or cost_usd < 0:
            raise ValueError("cargo negativo no permitido")
        new_spend = BudgetSpend(
            tokens=self._spend.tokens + tokens,
            tool_calls=self._spend.tool_calls + tool_calls,
            cost_usd=self._spend.cost_usd + cost_usd,
        )
        if not fits(self._budget, new_spend):
            raise BudgetExceeded(
                f"WHAT: presupuesto excedido | WHY: {new_spend} > {self._budget} | WHERE: BudgetMeter.charge"
            )
        self._spend = new_spend
        return self._spend


@dataclass(frozen=True)
class ArmRun:
    """Resultado de un brazo con su consumo.

    Args:
        name: Nombre del brazo.
        passed: True si superó la tarea/verifier.
        spend: Consumo observado.
    """

    name: str
    passed: bool
    spend: BudgetSpend


@dataclass(frozen=True)
class IsoBudgetComparison:
    """Comparación válida solo si ambos brazos respetaron el presupuesto.

    Args:
        valid: True si la comparación es iso-presupuesto.
        delta_pp: Diferencia de pass rate en puntos porcentuales.
        tokens_ratio: Tokens candidato / tokens base.
        reason: Motivo si ``valid`` es False.
    """

    valid: bool
    delta_pp: float
    tokens_ratio: float
    reason: str = ""


def compare_iso(budget: Budget, baseline: ArmRun, candidate: ArmRun) -> IsoBudgetComparison:
    """Compara dos brazos exigiendo presupuesto idéntico y respetado.

    Args:
        budget: Presupuesto común a ambos brazos.
        baseline: Brazo base.
        candidate: Brazo candidato.

    Returns:
        ``IsoBudgetComparison``; si algún brazo se excedió, ``valid=False``.
    """
    over = [arm.name for arm in (baseline, candidate) if not fits(budget, arm.spend)]
    if over:
        return IsoBudgetComparison(False, 0.0, 0.0, f"presupuesto excedido por: {', '.join(over)}")
    delta_pp = (int(candidate.passed) - int(baseline.passed)) * 100.0
    if baseline.spend.tokens == 0:
        ratio = 1.0 if candidate.spend.tokens == 0 else float("inf")
    else:
        ratio = round(candidate.spend.tokens / baseline.spend.tokens, 6)
    return IsoBudgetComparison(True, delta_pp, ratio)


__all__ = [
    "ArmRun",
    "Budget",
    "BudgetExceeded",
    "BudgetMeter",
    "BudgetSpend",
    "IsoBudgetComparison",
    "allocate_iso",
    "compare_iso",
    "fits",
    "remaining",
]
