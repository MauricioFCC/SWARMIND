"""cli_audit.py — Audita CLIs para que los agentes puedan manejarlos.

Uso:
    python scripts/cli_audit.py --paths scripts
    python scripts/cli_audit.py --paths scripts --strict
    python scripts/cli_audit.py --paths scripts --json
    python scripts/cli_audit.py --paths scripts --gate
    python scripts/cli_audit.py --paths scripts --write-baseline

Exit: 0 informativo (o sin hallazgos), 1 con `--strict`/`--gate` y
hallazgos/regresion, 2 rutas inválidas.

Spec: docs/specs/cli-contract.md; SP-20 en
docs/specs/retrospective-improvement-suite.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path

from harness.quality.cli_contract import CliIssue, Severity, audit_paths, render
from harness.quality.ratchet import evaluate_increase, load_counts, write_counts

BASELINE_PATH = Path(__file__).with_name("cli_audit_baseline.json")


def warning_counts(issues: Sequence[CliIssue]) -> dict[str, int]:
    """Cuenta WARN por regla (los ERROR no entran al baseline).

    Args:
        issues: Hallazgos del contrato de CLI.

    Returns:
        Mapa ordenado regla -> conteo de WARN.
    """
    counter = Counter(item.rule for item in issues if item.severity is Severity.WARN)
    return dict(sorted(counter.items()))


def evaluate_gate(
    issues: Sequence[CliIssue],
    baseline: Mapping[str, int],
) -> list[str]:
    """Evalua el gate: cualquier ERROR o WARN nuevo por regla falla.

    Args:
        issues: Hallazgos actuales.
        baseline: Conteo aceptado de WARN por regla.

    Returns:
        Lista de fallos legibles; vacia si no hay ERROR ni WARN nuevo.
    """
    errors = Counter(item.rule for item in issues if item.severity is Severity.ERROR)
    failures = [
        f"ERROR {rule}: {count} hallazgo(s) (no permitido)"
        for rule, count in sorted(errors.items())
    ]
    warnings = warning_counts(issues)
    failures.extend(evaluate_increase(warnings, baseline, label="cli"))
    return failures


def _build_parser() -> argparse.ArgumentParser:
    """Construye el parser CLI del contrato de CLI.

    Returns:
        Parser con ``--paths``, ``--strict``, ``--json``, ``--gate``,
        ``--write-baseline`` y ``--baseline``.
    """
    parser = argparse.ArgumentParser(description="Contrato de CLI para agentes")
    parser.add_argument("--paths", nargs="+", required=True, help="Archivos o directorios")
    parser.add_argument("--strict", action="store_true", help="Fallar si hay hallazgos")
    parser.add_argument("--json", action="store_true", help="Salida JSON")
    parser.add_argument("--gate", action="store_true", help="Fallar si ERROR o WARN sube")
    parser.add_argument(
        "--write-baseline", action="store_true", help="fijar baseline de WARN por regla"
    )
    parser.add_argument(
        "--baseline",
        default=str(BASELINE_PATH),
        help="ruta del baseline JSON (default: scripts/cli_audit_baseline.json)",
    )
    return parser


def main() -> int:
    """Punto de entrada de la CLI.

    Returns:
        0 informativo, 1 strict/gate con hallazgos, 2 rutas inválidas.
    """
    args = _build_parser().parse_args()

    missing = [path for path in args.paths if not Path(path).exists()]
    if missing:
        print("WHAT: rutas inexistentes: " + ", ".join(missing) + " | WHY: no se puede auditar | WHERE: --paths")
        return 2

    issues = audit_paths(args.paths)
    baseline_path = Path(args.baseline)
    if args.write_baseline:
        write_counts(baseline_path, warning_counts(issues))
    failures = evaluate_gate(issues, load_counts(baseline_path)) if args.gate else []
    if args.json:
        print(
            json.dumps(
                [
                    {
                        "rule": item.rule,
                        "severity": item.severity.value,
                        "path": item.path,
                        "detail": item.detail,
                    }
                    for item in issues
                ],
                indent=2,
                ensure_ascii=False,
            )
        )
    elif issues:
        print(render(issues))
        errors = sum(1 for item in issues if item.severity.value == "error")
        print(f"\n{len(issues)} hallazgo(s), {errors} ERROR.")
    else:
        print("cli_audit: sin hallazgos")

    if failures:
        print("\nGATE CLI: FAIL", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
    return 1 if (args.gate and failures) or (args.strict and issues) else 0


if __name__ == "__main__":
    sys.exit(main())
