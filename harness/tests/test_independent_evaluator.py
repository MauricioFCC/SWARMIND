"""Tests del evaluador independiente de claims (spec harness-evidence-suite, SP-07)."""

from __future__ import annotations

import pytest

from harness.evals.independent_evaluator import (
    Claim,
    EvaluationReport,
    evaluate_all,
    evaluate_claim,
)


def test_all_check_kinds_pass() -> None:
    """Todos los checks deterministas aceptan evidencia válida."""
    sha = "a" * 64
    evidence = {
        "tests": "10 passed",
        "count": "3",
        "presence": "ok",
        "digest": sha.upper(),
        "text": "resultado final",
    }
    claims = [
        Claim("c1", "equals", "tests", "10 passed"),
        Claim("c2", "contains", "text", "final"),
        Claim("c3", "nonzero", "count"),
        Claim("c4", "present", "presence"),
        Claim("c5", "digest", "digest", sha),
    ]
    verdicts = [evaluate_claim(claim, evidence) for claim in claims]
    assert all(verdict.passed for verdict in verdicts)


def test_failures_are_reported() -> None:
    """Falta de evidencia, mismatch y checks inválidos fallan."""
    evidence = {"num": "cero", "empty": " ", "digest": "no-hex", "text": "abc"}
    assert not evaluate_claim(Claim("c1", "equals", "missing", "x"), evidence).passed
    assert not evaluate_claim(Claim("c2", "equals", "text", "zzz"), evidence).passed
    assert not evaluate_claim(Claim("c3", "contains", "text", "zzz"), evidence).passed
    assert not evaluate_claim(Claim("c4", "nonzero", "num"), evidence).passed
    assert not evaluate_claim(Claim("c5", "present", "empty"), evidence).passed
    assert not evaluate_claim(Claim("c6", "digest", "digest", "b" * 64), evidence).passed
    assert not evaluate_claim(Claim("c7", "digest", "text", "b" * 64), evidence).passed


def test_self_report_is_ignored() -> None:
    """Cambiar el auto-reporte no altera el veredicto."""
    evidence = {"tests": "1 failed"}
    honest = Claim("c1", "equals", "tests", "2 passed", self_report="2 passed")
    lying = Claim("c1", "equals", "tests", "2 passed", self_report="todo verde")
    assert evaluate_claim(honest, evidence) == evaluate_claim(lying, evidence)
    assert not evaluate_claim(lying, evidence).passed


def test_report_aggregates_and_serializes() -> None:
    """EvaluationReport cuenta total/passed y ok exige todos verdes."""
    evidence = {"a": "1", "b": "2"}
    claims = [Claim("c1", "equals", "a", "1"), Claim("c2", "equals", "b", "2")]
    report = evaluate_all(claims, evidence)
    assert isinstance(report, EvaluationReport)
    assert (report.total, report.passed, report.ok) == (2, 2, True)
    data = report.to_dict()
    assert data["ok"] is True and data["total"] == 2
    failed = evaluate_all([Claim("c3", "equals", "a", "9")], evidence)
    assert not failed.ok and failed.passed == 0
    assert not evaluate_all([], evidence).ok


def test_duplicate_claim_ids_rejected() -> None:
    """No se permiten ids de claim duplicados."""
    claims = [Claim("c1", "present", "a"), Claim("c1", "present", "a")]
    with pytest.raises(ValueError):
        evaluate_all(claims, {"a": "1"})


__all__ = []
