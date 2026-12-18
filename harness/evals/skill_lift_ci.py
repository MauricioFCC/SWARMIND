"""skill_lift_ci.py — IC95% pareado para el skill lift (SP-10).

WHAT: calcula el lift pareado (skill-on vs skill-off) con intervalo de
confianza 95% usando la varianza de las diferencias pareadas.

WHY: ``skill_lift.py`` mide el delta puntual; decidir si una skill aporta
exige distinguir señal de ruido (SkillsBench, arXiv:2602.12670). El IC
pareado es más estrecho que comparar dos proporciones independientes.

WHERE: complementa ``harness.evals.skill_lift``; spec
``docs/specs/harness-evidence-suite.md``.

Fórmula: D_i = with_i - without_i en {-1, 0, 1}; media d = (n10 - n01) / n;
var(D) = (n10 + n01) / n - d²; SE = sqrt(var(D) / n); IC = d ± z·SE.

Complejidad: O(n) sobre pares.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

#: Veredicto del lift tras el IC.
LiftVerdict = Literal["useful", "neutral", "harmful"]


@dataclass(frozen=True)
class PairedLiftCI:
    """Lift pareado con intervalo de confianza.

    Args:
        skill: Skill evaluada.
        n_pairs: Pares (with, without) evaluados.
        delta_pp: Lift puntual en puntos porcentuales.
        ci_low_pp: Límite inferior IC95% en pp.
        ci_high_pp: Límite superior IC95% en pp.
        verdict: useful si ci_low > 0; harmful si ci_high < 0; neutral si no.
    """

    skill: str
    n_pairs: int
    delta_pp: float
    ci_low_pp: float
    ci_high_pp: float
    verdict: LiftVerdict


def _paired_counts(pairs: Iterable[tuple[bool, bool]]) -> tuple[int, int, int]:
    """Cuenta pares totales, discordantes +1 y discordantes -1.

    Args:
        pairs: Pares ``(with_pass, without_pass)``.

    Returns:
        ``(n, n10, n01)`` donde n10 = with si without no, n01 = al revés.

    Raises:
        ValueError: Si un par no tiene dos booleanos o no hay pares.
    """
    items = list(pairs)
    if not items:
        raise ValueError("analyze_pairs requiere al menos un par")
    for left, right in items:
        if not isinstance(left, bool) or not isinstance(right, bool):
            raise TypeError("cada par debe ser (bool, bool)")
    n10 = sum(1 for left, right in items if left and not right)
    n01 = sum(1 for left, right in items if right and not left)
    return len(items), n10, n01


def _classify(low_pp: float, high_pp: float) -> LiftVerdict:
    """Clasifica el lift según si el IC cruza cero.

    Args:
        low_pp: Límite inferior pp.
        high_pp: Límite superior pp.

    Returns:
        Veredicto ``useful``, ``harmful`` o ``neutral``.
    """
    if low_pp > 0.0:
        return "useful"
    if high_pp < 0.0:
        return "harmful"
    return "neutral"


def analyze_pairs(skill: str, pairs: Iterable[tuple[bool, bool]], *, z: float = 1.96) -> PairedLiftCI:
    """Calcula lift pareado e IC95% (aprox. normal sobre diferencias).

    Args:
        skill: Nombre de la skill.
        pairs: Pares ``(with_pass, without_pass)``.
        z: Cuantil normal (1.96 para 95%).

    Returns:
        ``PairedLiftCI`` redondeado a 4 decimales en pp.

    Raises:
        ValueError: Si ``z <= 0`` o los pares son inválidos.
    """
    if z <= 0:
        raise ValueError("z debe ser > 0")
    n, n10, n01 = _paired_counts(pairs)
    delta = (n10 - n01) / n
    variance = max(0.0, (n10 + n01) / n - delta * delta)
    margin = z * math.sqrt(variance / n)
    low_pp = round(max(-1.0, delta - margin) * 100.0, 4)
    high_pp = round(min(1.0, delta + margin) * 100.0, 4)
    return PairedLiftCI(
        skill=skill,
        n_pairs=n,
        delta_pp=round(delta * 100.0, 4),
        ci_low_pp=low_pp,
        ci_high_pp=high_pp,
        verdict=_classify(low_pp, high_pp),
    )


__all__ = ["LiftVerdict", "PairedLiftCI", "analyze_pairs"]
