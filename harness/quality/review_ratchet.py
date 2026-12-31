"""Conteo de hallazgos de ``review_rules`` por regla (SP-20).

WHAT: agrega los hallazgos de ``harness.quality.review_rules`` en un mapa
``rule_id -> conteo`` ordenado, incluyendo las reglas conocidas con conteo 0.

WHY: el ratchet versionado necesita conteos por ``rule_id`` reproducibles y
solo debe fallar cuando una regla sube respecto al baseline.

WHERE: ``harness/quality/review_ratchet.py`` y
``scripts/check_review_rules_ratchet.py``.

Coste: O(H + R log R) para H hallazgos y R reglas.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

from harness.quality.review_rules import DEFAULT_RULES, Finding, scan_paths


def count_findings(findings: Iterable[Finding]) -> dict[str, int]:
    """Cuenta hallazgos por ``rule_id`` con claves estables y ordenadas.

    Args:
        findings: Hallazgos de ``review_rules``.

    Returns:
        Mapa ``rule_id -> conteo`` que incluye las reglas por defecto con 0.
    """
    counter = Counter(item.rule_id for item in findings)
    counts = {rule.id: counter.get(rule.id, 0) for rule in DEFAULT_RULES}
    for rule_id in sorted(counter):
        counts.setdefault(rule_id, counter[rule_id])
    return dict(sorted(counts.items()))


def scan_counts(
    paths: Sequence[str | Path],
    *,
    root: Path,
) -> dict[str, int]:
    """Escanea rutas y devuelve el conteo de hallazgos por regla.

    Args:
        paths: Archivos o directorios a escanear.
        root: Raiz para resolver rutas relativas.

    Returns:
        Conteos por ``rule_id`` ordenados.
    """
    resolved = [Path(path) if Path(path).is_absolute() else root / path for path in paths]
    return count_findings(scan_paths(resolved))


def baseline_snapshot(counts: Mapping[str, int]) -> dict[str, int]:
    """Normaliza un mapa de conteos para persistirlo como baseline.

    Args:
        counts: Conteos por regla.

    Returns:
        Copia ordenada de los conteos.
    """
    return {str(key): int(value) for key, value in sorted(counts.items())}
