"""Mapa modulo -> tests por imports AST y gate de modulos nuevos (SP-21).

WHAT: construye el grafo de imports de ``harness`` y reporta por modulo
``tests_directos``, ``tests_por_import`` y ``sin_cobertura``. Con ``--gate``
falla si un modulo sin cobertura no estaba en el baseline versionado.

Uso:
    python scripts/module_test_map.py --json
    python scripts/module_test_map.py --write-baseline
    python scripts/module_test_map.py --gate

Exit: 0 = OK; 1 = modulo nuevo sin cobertura (con --gate); 2 = uso invalido.

Spec: docs/specs/retrospective-improvement-suite.md (SP-21).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.quality.module_test_map import (
    build_map,
    evaluate_new,
    load_baseline,
    write_baseline,
)

BASELINE_PATH = Path(__file__).with_name("module_test_map_baseline.json")


def _build_parser() -> argparse.ArgumentParser:
    """Construye el parser CLI del mapa modulo -> tests.

    Returns:
        Parser con ``--gate``, ``--write-baseline``, ``--json`` y
        ``--baseline``.
    """
    parser = argparse.ArgumentParser(description="Mapa modulo -> tests por imports AST")
    parser.add_argument("--gate", action="store_true", help="falla si hay modulo nuevo sin test")
    parser.add_argument(
        "--write-baseline", action="store_true", help="fija el baseline de sin_cobertura"
    )
    parser.add_argument("--json", action="store_true", help="salida JSON completa")
    parser.add_argument(
        "--baseline",
        default=str(BASELINE_PATH),
        help="baseline JSON (default: scripts/module_test_map_baseline.json)",
    )
    return parser


def _emit_text(report: dict[str, object], failures: list[str]) -> None:
    """Imprime el resumen legible del mapa y sus fallos.

    Args:
        report: Reporte de ``build_map``.
        failures: Fallos del gate.
    """
    summary = report["summary"]
    assert isinstance(summary, dict)
    print(
        f"Modulos: {summary['modules']} | cubiertos: {summary['covered']} | "
        f"sin_cobertura: {summary['uncovered']}"
    )
    uncovered = report["uncovered"]
    assert isinstance(uncovered, list)
    for path in uncovered:
        print(f"  SIN_COBERTURA {path}")
    for failure in failures:
        print(f"  FAIL {failure}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    """Entrypoint del mapa modulo -> tests.

    Args:
        argv: Argumentos CLI (``None`` usa ``sys.argv``).

    Returns:
        0 OK, 1 regresion con ``--gate``, 2 uso invalido.
    """
    args = _build_parser().parse_args(argv)
    report = build_map(ROOT)
    baseline_path = Path(args.baseline)
    uncovered = report["uncovered"]
    assert isinstance(uncovered, list)
    if args.write_baseline:
        write_baseline(baseline_path, uncovered)
    baseline = load_baseline(baseline_path)
    failures = evaluate_new(uncovered, baseline)
    if args.json:
        payload = {**report, "baseline": baseline, "failures": failures}
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
    else:
        _emit_text(report, failures)
    if failures and args.gate:
        print("\nGATE MODULE_TEST_MAP: FAIL", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
