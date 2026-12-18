"""independent_evaluator.py — evaluador independiente basado en evidencia (SP-07).

WHAT: verifica claims contra evidencia observable (valores/hashes aportados
por el verificador) sin leer el auto-reporte del agente.

WHY: un agente que se autoevalúa hereda sus puntos ciegos; el evaluador debe
ser un componente separado (maker-checker / arXiv:2607.12227).

WHERE: research ``docs/research/frontier-2026-12-18-harness-evidence.md``;
spec ``docs/specs/harness-evidence-suite.md``.

Complejidad: O(|claims|) tiempo, O(1) por claim.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

#: Checks deterministas disponibles.
CheckKind = Literal["equals", "contains", "nonzero", "present", "digest"]

#: Regex de sha256 hex.
_SHA_RE = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class Claim:
    """Afirmación verificable emitida por un agente.

    Args:
        claim_id: Identificador único.
        check: Tipo de comprobación.
        ref: Clave de la evidencia a consultar.
        expected: Valor esperado (vacío si no aplica).
        self_report: Texto del agente; se guarda pero NUNCA se evalúa.
    """

    claim_id: str
    check: CheckKind
    ref: str
    expected: str = ""
    self_report: str = ""


@dataclass(frozen=True)
class Verdict:
    """Resultado de verificar un claim.

    Args:
        claim_id: Claim evaluado.
        passed: True si la evidencia satisface el check.
        detail: Explicación legible.
    """

    claim_id: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class EvaluationReport:
    """Reporte del evaluador independiente.

    Args:
        verdicts: Veredictos en el orden de los claims.
    """

    verdicts: tuple[Verdict, ...]

    @property
    def total(self) -> int:
        """Número de claims evaluados.

        Returns:
            Total de veredictos.
        """
        return len(self.verdicts)

    @property
    def passed(self) -> int:
        """Número de claims aprobados.

        Returns:
            Conteo de veredictos passed.
        """
        return sum(1 for verdict in self.verdicts if verdict.passed)

    @property
    def ok(self) -> bool:
        """True solo si hay al menos un claim y todos pasan.

        Returns:
            Booleano de aprobación global.
        """
        return self.total > 0 and self.passed == self.total

    def to_dict(self) -> dict[str, object]:
        """Serializa el reporte.

        Returns:
            Dict JSON-ready.
        """
        return {
            "ok": self.ok,
            "total": self.total,
            "passed": self.passed,
            "verdicts": [{"claim_id": v.claim_id, "passed": v.passed, "detail": v.detail} for v in self.verdicts],
        }


def _check_equals(actual: str, expected: str) -> tuple[bool, str]:
    """Compara igualdad exacta.

    Args:
        actual: Valor observado.
        expected: Valor esperado.

    Returns:
        ``(passed, detail)``.
    """
    return actual == expected, "coincide" if actual == expected else f"esperado {expected!r}, observado {actual!r}"


def _check_contains(actual: str, expected: str) -> tuple[bool, str]:
    """Comprueba subcadena.

    Args:
        actual: Valor observado.
        expected: Subcadena esperada.

    Returns:
        ``(passed, detail)``.
    """
    ok = expected in actual
    return ok, "contiene" if ok else f"{expected!r} no aparece en el valor observado"


def _check_nonzero(actual: str, _expected: str) -> tuple[bool, str]:
    """Comprueba que el valor numérico observado no sea cero.

    Args:
        actual: Valor observado.
        _expected: Ignorado.

    Returns:
        ``(passed, detail)``.
    """
    try:
        value = float(actual)
    except ValueError:
        return False, f"no numerico: {actual!r}"
    return bool(value), f"valor={value}"


def _check_present(actual: str, _expected: str) -> tuple[bool, str]:
    """Comprueba que la evidencia exista y no esté vacía.

    Args:
        actual: Valor observado.
        _expected: Ignorado.

    Returns:
        ``(passed, detail)``.
    """
    ok = bool(actual.strip())
    return ok, "presente" if ok else "evidencia vacia"


def _check_digest(actual: str, expected: str) -> tuple[bool, str]:
    """Compara dos sha256 hex válidos.

    Args:
        actual: Hash observado.
        expected: Hash esperado.

    Returns:
        ``(passed, detail)``.
    """
    left, right = actual.strip().lower(), expected.strip().lower()
    if not _SHA_RE.match(left) or not _SHA_RE.match(right):
        return False, "sha256 invalido"
    return left == right, "digest coincide" if left == right else "digest distinto"


_CHECKS: dict[str, Callable[[str, str], tuple[bool, str]]] = {
    "equals": _check_equals,
    "contains": _check_contains,
    "nonzero": _check_nonzero,
    "present": _check_present,
    "digest": _check_digest,
}


def evaluate_claim(claim: Claim, evidence: Mapping[str, str]) -> Verdict:
    """Evalúa un claim contra la evidencia (ignora ``self_report``).

    Args:
        claim: Afirmación a verificar.
        evidence: Mapa ref -> valor verificado por el evaluador.

    Returns:
        ``Verdict`` con passed y detalle.
    """
    if claim.ref not in evidence:
        return Verdict(claim.claim_id, False, f"falta evidencia para {claim.ref!r}")
    check = _CHECKS.get(claim.check)
    if check is None:
        return Verdict(claim.claim_id, False, f"check desconocido: {claim.check!r}")
    passed, detail = check(str(evidence[claim.ref]), claim.expected)
    return Verdict(claim.claim_id, passed, detail)


def evaluate_all(claims: Sequence[Claim], evidence: Mapping[str, str]) -> EvaluationReport:
    """Evalúa una lista de claims.

    Args:
        claims: Claims a verificar.
        evidence: Evidencia verificada.

    Returns:
        ``EvaluationReport``.

    Raises:
        ValueError: Si hay ``claim_id`` duplicados.
    """
    ids = [claim.claim_id for claim in claims]
    if len(ids) != len(set(ids)):
        raise ValueError("claim_id duplicado en evaluate_all")
    verdicts = tuple(evaluate_claim(claim, evidence) for claim in claims)
    return EvaluationReport(verdicts)


__all__ = [
    "CheckKind",
    "Claim",
    "EvaluationReport",
    "Verdict",
    "evaluate_all",
    "evaluate_claim",
]
