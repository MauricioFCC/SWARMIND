"""Ratchet de cobertura por paquete (SP-16 fase 2).

WHAT: lee el reporte JSON de coverage.py, agrega la cobertura por paquete
bajo ``harness/`` y falla si un paquete baja respecto a
``scripts/coverage_baseline.json`` o si aparece un paquete nuevo sin baseline.

Uso:
    python scripts/check_coverage_ratchet.py --report coverage.json --gate
    python scripts/check_coverage_ratchet.py --report coverage.json --write-baseline
    python scripts/check_coverage_ratchet.py --report coverage.json --json

Exit: 0 = OK; 1 = regresion (con --gate); 2 = reporte ausente/invalido.

Spec: docs/specs/retrospective-improvement-suite.md (SP-16, AC-COV3).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.quality.coverage_ratchet import (
    aggregate,
    evaluate,
    load_baseline,
    load_report,
    write_baseline,
)

BASELINE_PATH = Path(__file__).with_name("coverage_baseline.json")


def _build_parser() -> argparse.ArgumentParser:
    """Construye el parser CLI del ratchet de cobertura.

    Returns:
        Parser con ``--report``, ``--baseline``, ``--gate``,
        ``--write-baseline`` y ``--json``.
    """
    parser = argparse.ArgumentParser(description="Ratchet de cobertura por paquete")
    parser.add_argument("--report", default="coverage.json", help="JSON de coverage.py")
    parser.add_argument(
        "--baseline",
        default=str(BASELINE_PATH),
        help="baseline JSON (default: scripts/coverage_baseline.json)",
    )
    parser.add_argument("--gate", action="store_true", help="falla si un paquete baja")
    parser.add_argument(
        "--write-baseline", action="store_true", help="fija el baseline actual"
    )
    parser.add_argument("--json", action="store_true", help="salida JSON")
    return parser


def _emit_json(
    counts: dict[str, float],
    baseline: dict[str, float],
    failures: list[str],
    global_percent: float | None,
) -> None:
    """Imprime el reporte JSON estable del ratchet de cobertura.

    Args:
        counts: Porcentajes actuales por paquete.
        baseline: Baseline cargado.
        failures: Fallos de regresion.
        global_percent: Cobertura global del reporte, si esta disponible.
    """
    payload = {
        "baseline": baseline,
        "counts": counts,
        "failures": failures,
        "global": global_percent,
        "total": len(counts),
    }
    print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))


def _emit_text(counts: dict[str, float], baseline: dict[str, float]) -> None:
    """Imprime el reporte legible de cobertura por paquete.

    Args:
        counts: Porcentajes actuales por paquete.
        baseline: Baseline cargado.
    """
    print(f"Cobertura por paquete ({len(counts)} paquetes)")
    for package in sorted(counts):
        previous = baseline.get(package)
        ref = f"{previous:.2f}%" if previous is not None else "sin baseline"
        print(f"  {package:<28} actual={counts[package]:6.2f}%  baseline={ref}")


def _global_percent(payload: dict[str, object]) -> float | None:
    """Extrae el porcentaje global del reporte de coverage.py.

    Args:
        payload: Reporte JSON.

    Returns:
        Porcentaje redondeado o ``None`` si no esta presente.
    """
    totals = payload.get("totals")
    if not isinstance(totals, dict):
        return None
    percent = totals.get("percent_covered")
    return round(float(percent), 2) if isinstance(percent, int | float) else None


def main(argv: list[str] | None = None) -> int:
    """Entrypoint del ratchet de cobertura.

    Args:
        argv: Argumentos CLI (``None`` usa ``sys.argv``).

    Returns:
        0 OK, 1 regresion con ``--gate``, 2 reporte invalido.
    """
    args = _build_parser().parse_args(argv)
    try:
        payload = load_report(Path(args.report))
    except (TypeError, ValueError) as exc:
        print(f"WHAT: {exc} | WHY: sin reporte no hay ratchet | WHERE: --report", file=sys.stderr)
        return 2
    counts = aggregate(payload["files"])
    baseline_path = Path(args.baseline)
    if args.write_baseline:
        write_baseline(baseline_path, counts)
    baseline = load_baseline(baseline_path)
    failures = evaluate(counts, baseline)
    global_percent = _global_percent(payload)
    if args.json:
        _emit_json(counts, baseline, failures, global_percent)
    else:
        _emit_text(counts, baseline)
    if failures and args.gate:
        print("\nGATE COVERAGE: FAIL", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
