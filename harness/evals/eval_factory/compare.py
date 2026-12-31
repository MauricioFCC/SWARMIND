"""Comparacion de reportes de evaluacion.

Submodulo interno del paquete :mod:`harness.evals.eval_factory`.

Extraido de forma mecanica desde ``eval_factory.py`` (regla AGR: archivos
< 500 lineas). Define ``compare_reports``. Los cuerpos son identicos al
original; solo cambia la ubicacion fisica del codigo.
"""

from __future__ import annotations

from .models import EvalDiff, EvalReport, EvalResult


def _validate_report_pair(before: EvalReport, after: EvalReport) -> None:
    """Valida que ambos reportes sean instancias de EvalReport.

    Args:
        before: Reporte anterior.
        after: Reporte posterior.

    Raises:
        TypeError: Si before o after no son EvalReport.
    """
    if not isinstance(before, EvalReport) or not isinstance(after, EvalReport):
        raise TypeError(
            "Tanto 'before' como 'after' deben ser instancias de EvalReport. "
            "WHAT: tipo invalido | WHERE: compare_reports()"
        )


def _index_results(report: EvalReport) -> dict[tuple[str, str], EvalResult]:
    """Indexa resultados por (layer, metric) para busqueda rapida.

    Args:
        report: Reporte cuyos resultados se indexan.

    Returns:
        Dict (layer, metric) -> EvalResult.
    """
    index: dict[tuple[str, str], EvalResult] = {}
    for res in report.results:
        index[res.layer, res.metric] = res
    return index


def _classify_results(
    after: EvalReport, before_index: dict[tuple[str, str], EvalResult]
) -> tuple[list[EvalResult], list[EvalResult], list[EvalResult]]:
    """Clasifica resultados posteriores en regresiones, mejoras y nuevos.

    Args:
        after: Reporte actual o posterior.
        before_index: Indice (layer, metric) -> EvalResult anterior.

    Returns:
        Tupla (regressions, improvements, new_evals).
    """
    regressions: list[EvalResult] = []
    improvements: list[EvalResult] = []
    new_evals: list[EvalResult] = []
    for after_res in after.results:
        before_res = before_index.get((after_res.layer, after_res.metric))
        if before_res is None:
            new_evals.append(after_res)
        elif before_res.passed and not after_res.passed:
            regressions.append(after_res)
        elif not before_res.passed and after_res.passed:
            improvements.append(after_res)
    return regressions, improvements, new_evals


def compare_reports(before: EvalReport, after: EvalReport) -> EvalDiff:
    """Compara dos reportes secuenciales (before/after) y produce un EvalDiff.

    Detecta regresiones (resultados que antes pasaban y ahora fallan),
    mejoras (antes fallaban y ahora pasan) y nuevas metricas.

    Args:
        before: Reporte de referencia anterior en el tiempo.
        after: Reporte actual o posterior.

    Returns:
        EvalDiff con las diferencias categorizadas.

    Raises:
        TypeError: Si before o after no son instancias de EvalReport.
    """
    _validate_report_pair(before, after)
    before_index = _index_results(before)
    regressions, improvements, new_evals = _classify_results(after, before_index)
    before_rate = before.pass_rate if before.total > 0 else 0.0
    after_rate = after.pass_rate if after.total > 0 else 0.0
    score_change = after_rate - before_rate
    return EvalDiff(
        regressions=regressions, improvements=improvements,
        new=new_evals, score_change=round(score_change, 4),
    )
