"""canary.py — Canary de prompts/skills con decisión estadística.

WHAT: asigna sesiones a cohortes deterministas (hash), mide fallos por etapa y
decide PROMOTE/HOLD/ROLLBACK con una cota de Wilson y una regla fail-safe para
fallos críticos.

WHY: `self_update` protege el código, no los prompts/skills: un cambio puede
degradar la tasa de éxito sin romper tests. Google SRE (*Canarying Releases*)
expone el cambio gradual; la cota de Wilson permite decidir con muestras
pequeñas sin mirar solo la media.

WHERE: `scripts/canary.py` (CLI); usable antes de publicar un cambio de prompt
o skill. Research: `docs/research/frontier-2026-12-08-canary.md`.

Coste: O(1) por muestra, O(S) por plan; sin red ni dependencias.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import Enum

#: z para un intervalo de confianza del 95 %.
DEFAULT_Z = 1.96

#: Mínimo de muestras por defecto antes de decidir.
DEFAULT_MIN_SAMPLES = 100


class Verdict(str, Enum):
    """Resultado de evaluar una etapa del canary."""

    PROMOTE = "promote"
    HOLD = "hold"
    ROLLBACK = "rollback"


@dataclass(frozen=True)
class StageEvaluation:
    """Evaluación de una etapa.

    Args:
        stage: Porcentaje de exposición (1..100).
        samples: Sesiones observadas.
        failures: Fallos observados.
        lower: Cota inferior de Wilson para la tasa de fallo.
        upper: Cota superior de Wilson.
        verdict: Decisión de la etapa.
    """

    stage: int
    samples: int
    failures: int
    lower: float
    upper: float
    verdict: Verdict


@dataclass(frozen=True)
class CanaryReport:
    """Resultado de evaluar un plan completo.

    Args:
        decision: Decisión final (la de la primera etapa que no promueve o
            PROMOTE si todas promueven).
        next_percent: Exposición recomendada a continuación.
        evaluations: Etapas evaluadas en orden.
    """

    decision: Verdict
    next_percent: int
    evaluations: tuple[StageEvaluation, ...]


def _validate_rate(value: float, name: str) -> float:
    """Valida una tasa en [0, 1].

    Args:
        value: Tasa a validar.
        name: Nombre para el mensaje.

    Returns:
        La tasa validada.

    Raises:
        ValueError: Si está fuera de [0, 1] (WHAT/WHY/WHERE).
    """
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"WHAT: {name} fuera de [0,1] ({value}) | WHY: no es una tasa | WHERE: canary")
    return value


def bucket(unit_id: str, salt: str = "") -> int:
    """Asigna una unidad (sesión) a un bucket 0..99 de forma determinista.

    Args:
        unit_id: Identificador estable (p. ej. id de sesión).
        salt: Sal para separar experimentos.

    Returns:
        Bucket en ``0..99`` derivado de SHA-256.

    Raises:
        ValueError: Si ``unit_id`` está vacío.
    """
    if not unit_id.strip():
        raise ValueError("WHAT: unit_id vacio | WHY: no se puede asignar cohorte | WHERE: canary.bucket")
    digest = hashlib.sha256(f"{salt}:{unit_id}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % 100


def assign(unit_id: str, percent: int, salt: str = "") -> bool:
    """Decide si una unidad entra en la cohorte del ``percent``.

    Args:
        unit_id: Identificador estable.
        percent: Porcentaje de exposición (0..100).
        salt: Sal del experimento.

    Returns:
        True si la unidad cae dentro del porcentaje.

    Raises:
        ValueError: Si ``percent`` está fuera de ``0..100``.
    """
    if not 0 <= percent <= 100:
        raise ValueError(
            f"WHAT: percent fuera de 0..100 ({percent}) | WHY: no es una exposicion valida | WHERE: canary.assign"
        )
    return bucket(unit_id, salt) < percent


def wilson_bounds(failures: int, samples: int, z: float = DEFAULT_Z) -> tuple[float, float]:
    """Cota de Wilson para la tasa de fallo.

    Args:
        failures: Fallos observados (0..samples).
        samples: Muestras observadas (>= 0).
        z: Cuantil normal (1.96 = 95 %).

    Returns:
        ``(lower, upper)`` acotadas a ``[0, 1]``; ``(0, 1)`` sin muestra.

    Raises:
        ValueError: Si ``failures`` o ``samples`` son inválidos.
    """
    if samples < 0 or failures < 0 or failures > samples:
        raise ValueError(
            f"WHAT: conteos invalidos (failures={failures}, samples={samples}) | "
            "WHY: la proporcion no existe | WHERE: canary.wilson_bounds"
        )
    if samples == 0:
        return 0.0, 1.0
    p = failures / samples
    denom = 1 + z * z / samples
    center = (p + z * z / (2 * samples)) / denom
    margin = (z / denom) * ((p * (1 - p) / samples + z * z / (4 * samples * samples)) ** 0.5)
    return max(0.0, center - margin), min(1.0, center + margin)


def _verdict_from_bounds(
    lower: float,
    upper: float,
    samples: int,
    min_samples: int,
    limit: float,
    critical_failures: int,
) -> Verdict:
    """Traduce cotas y conteos a un veredicto (reglas en orden).

    Args:
        lower: Cota inferior de Wilson.
        upper: Cota superior de Wilson.
        samples: Sesiones observadas.
        min_samples: Mínimo para decidir.
        limit: Tasa máxima aceptable.
        critical_failures: Fallos que fuerzan rollback.

    Returns:
        Veredicto de la etapa.
    """
    if samples < min_samples:
        return Verdict.HOLD
    if critical_failures > 0 or lower > limit:
        return Verdict.ROLLBACK
    if upper <= limit:
        return Verdict.PROMOTE
    return Verdict.HOLD


def evaluate_stage(
    samples: int,
    failures: int,
    max_fail_rate: float,
    min_samples: int = DEFAULT_MIN_SAMPLES,
    critical_failures: int = 0,
    z: float = DEFAULT_Z,
) -> StageEvaluation:
    """Evalúa una etapa del canary.

    Args:
        samples: Sesiones observadas.
        failures: Fallos observados.
        max_fail_rate: Tasa de fallo máxima aceptable (0..1).
        min_samples: Muestras mínimas antes de decidir.
        critical_failures: Fallos que fuerzan rollback (p. ej. pérdida de datos).
        z: Cuantil normal para la cota.

    Returns:
        Evaluación con veredicto.

    Raises:
        ValueError: Si la tasa o los conteos son inválidos.
    """
    limit = _validate_rate(max_fail_rate, "max_fail_rate")
    lower, upper = wilson_bounds(failures, samples, z)
    verdict = _verdict_from_bounds(lower, upper, samples, min_samples, limit, critical_failures)
    return StageEvaluation(0, samples, failures, lower, upper, verdict)


def _evaluate_percent(
    percent: int,
    outcome: tuple[int, int],
    limit: float,
    min_samples: int,
    critical: int,
    z: float,
) -> StageEvaluation:
    """Evalúa una etapa concreta de un plan.

    Args:
        percent: Exposición de la etapa.
        outcome: ``(samples, failures)``.
        limit: Tasa máxima aceptable.
        min_samples: Mínimo para decidir.
        critical: Fallos críticos de la etapa.
        z: Cuantil normal.

    Returns:
        Evaluación de la etapa.
    """
    samples, failures = outcome
    lower, upper = wilson_bounds(failures, samples, z)
    verdict = _verdict_from_bounds(lower, upper, samples, min_samples, limit, critical)
    return StageEvaluation(percent, samples, failures, lower, upper, verdict)


def evaluate_plan(
    stages: Sequence[int],
    outcomes: Mapping[int, tuple[int, int]],
    max_fail_rate: float,
    min_samples: int = DEFAULT_MIN_SAMPLES,
    criticals: Mapping[int, int] | None = None,
    z: float = DEFAULT_Z,
) -> CanaryReport:
    """Evalúa un plan de etapas hasta la primera que no promueve.

    Args:
        stages: Porcentajes en orden (p. ej. ``(5, 20, 50, 100)``).
        outcomes: ``percent -> (samples, failures)``.
        max_fail_rate: Tasa de fallo máxima aceptable.
        min_samples: Muestras mínimas por etapa.
        criticals: ``percent -> fallos críticos`` (opcional).
        z: Cuantil normal.

    Returns:
        ``CanaryReport`` con la decisión y el siguiente porcentaje.
    """
    limit = _validate_rate(max_fail_rate, "max_fail_rate")
    return _first_non_promote(stages, outcomes, limit, min_samples, criticals or {}, z)


def _first_non_promote(
    stages: Sequence[int],
    outcomes: Mapping[int, tuple[int, int]],
    limit: float,
    min_samples: int,
    critical_map: Mapping[int, int],
    z: float,
) -> CanaryReport:
    """Recorre etapas hasta la primera que no promueve.

    Args:
        stages: Porcentajes en orden.
        outcomes: ``percent -> (samples, failures)``.
        limit: Tasa máxima aceptable.
        min_samples: Mínimo por etapa.
        critical_map: ``percent -> fallos críticos``.
        z: Cuantil normal.

    Returns:
        ``CanaryReport`` con la decisión.
    """
    evaluations: list[StageEvaluation] = []
    for percent in stages:
        if percent not in outcomes:
            return CanaryReport(Verdict.HOLD, percent, tuple(evaluations))
        result = _evaluate_percent(percent, outcomes[percent], limit, min_samples, critical_map.get(percent, 0), z)
        evaluations.append(result)
        if result.verdict is not Verdict.PROMOTE:
            return CanaryReport(result.verdict, percent, tuple(evaluations))
    return CanaryReport(Verdict.PROMOTE, 100, tuple(evaluations))


__all__ = [
    "DEFAULT_MIN_SAMPLES",
    "DEFAULT_Z",
    "CanaryReport",
    "StageEvaluation",
    "Verdict",
    "assign",
    "bucket",
    "evaluate_plan",
    "evaluate_stage",
    "wilson_bounds",
]
