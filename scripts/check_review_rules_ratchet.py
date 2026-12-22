"""Ratchet de hallazgos de ``review_rules`` por regla (SP-20).

WHAT: escanea ``harness`` y ``scripts`` con las reglas deterministas de
``harness.quality.review_rules``, cuenta hallazgos por ``rule_id`` y falla
solo si alguna regla sube respecto a ``scripts/review_rules_baseline.json``.

Uso:
    python scripts/check_review_rules_ratchet.py --write-baseline
    python scripts/check_review_rules_ratchet.py --gate
    python scripts/check_review_rules_ratchet.py --json
    python scripts/check_review_rules_ratchet.py --paths harness --json

Exit: 0 = OK; 1 = regresion (con --gate); 2 = ruta inexistente.

Spec: docs/specs/retrospective-improvement-suite.md (SP-20, AC-RR1).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.quality.ratchet import (
    evaluate_increase,
    load_counts,
    write_counts,
)
from harness.quality.review_ratchet import scan_counts

BASELINE_PATH = Path(__file__).with_name("review_rules_baseline.json")
TARGETS: tuple[str, ...] = ("harness", "scripts")


def _build_parser() -> argparse.ArgumentParser:
    """Construye el parser CLI del ratchet de review_rules.

    Returns:
        Parser con ``--gate``, ``--write-baseline``, ``--json``, ``--paths``
        y ``--baseline``.
    """
    parser = argparse.ArgumentParser(description="Ratchet de review_rules por rule_id")
    parser.add_argument("--gate", action="store_true", help="falla si una regla sube")
    parser.add_argument(
        "--write-baseline", action="store_true", help="fija el baseline actual"
    )
    parser.add_argument("--json", action="store_true", help="salida JSON")
    parser.add_argument(
        "--paths",
        nargs="+",
        default=list(TARGETS),
        help=f"rutas a escanear (default: {' '.join(TARGETS)})",
    )
    parser.add_argument(
        "--baseline",
        default=str(BASELINE_PATH),
        help="ruta del baseline JSON (default: scripts/review_rules_baseline.json)",
    )
    return parser


def _emit_json(
    counts: dict[str, int],
    baseline: dict[str, int],
    failures: list[str],
) -> None:
    """Imprime el reporte JSON estable del ratchet.

    Args:
        counts: Conteos actuales por regla.
        baseline: Conteos aceptados por regla.
        failures: Fallos de regresion.
    """
    payload = {
        "baseline": baseline,
        "counts": counts,
        "failures": failures,
        "total": sum(counts.values()),
    }
    print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))


def _emit_text(counts: dict[str, int], baseline: dict[str, int]) -> None:
    """Imprime el reporte legible de conteos por regla.

    Args:
        counts: Conteos actuales por regla.
        baseline: Conteos aceptados por regla.
    """
    print(
        f"review_rules: {sum(counts.values())} hallazgos "
        f"(baseline {sum(baseline.values())})"
    )
    for rule_id in sorted(set(counts) | set(baseline)):
        print(
            f"  {rule_id:<6} actual={counts.get(rule_id, 0):<5} "
            f"baseline={baseline.get(rule_id, 0)}"
        )


def main(argv: list[str] | None = None) -> int:
    """Entrypoint del ratchet de review_rules.

    Args:
        argv: Argumentos CLI (``None`` usa ``sys.argv``).

    Returns:
        0 OK, 1 regresion con ``--gate``, 2 ruta inexistente.
    """
    args = _build_parser().parse_args(argv)
    missing = [
        path
        for path in args.paths
        if not (Path(path) if Path(path).is_absolute() else ROOT / path).exists()
    ]
    if missing:
        print(
            "WHAT: rutas inexistentes: " + ", ".join(missing) + " | WHY: no se puede escanear | WHERE: --paths",
            file=sys.stderr,
        )
        return 2
    counts = scan_counts(args.paths, root=ROOT)
    baseline_path = Path(args.baseline)
    if args.write_baseline:
        write_counts(baseline_path, counts)
    baseline = load_counts(baseline_path)
    failures = evaluate_increase(counts, baseline, label="review_rules")
    if args.json:
        _emit_json(counts, baseline, failures)
    else:
        _emit_text(counts, baseline)
    if failures and args.gate:
        print("\nGATE REVIEW_RULES: FAIL", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
