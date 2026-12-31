"""Gate/ratchet de excepciones silenciosas (regla ERR del repo).

WHAT: escanea el AST de ``harness`` (sin tests) y ``scripts``, cuenta
handlers ``except`` cuyo cuerpo solo hace ``pass``/``continue``/``break``/
``return None`` y falla si algún conteo sube respecto al baseline versionado
``scripts/silent_except_baseline.json``.

WHY: la deuda existente se acepta (71 handlers) y solo puede bajar; un
``except`` mudo nuevo se bloquea en el gate. Mismo patrón de ratchet que
``scripts/check_ruff_ratchet.py``.

Uso:
    python scripts/check_silent_except.py            # reporta conteos
    python scripts/check_silent_except.py --gate     # falla si sube
    python scripts/check_silent_except.py --write-baseline
    python scripts/check_silent_except.py --json

Exit: 0 = OK; 1 = regresión; 2 = error de uso.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.quality.silent_except import (
    SILENT_KINDS,
    count_by_kind,
    evaluate,
    load_baseline,
    scan_paths,
    write_baseline,
)

BASELINE_PATH = Path(__file__).with_name("silent_except_baseline.json")
TARGETS: tuple[str, ...] = ("harness", "scripts")


def _build_parser() -> argparse.ArgumentParser:
    """Construye el parser CLI del ratchet de excepciones silenciosas.

    Returns:
        Parser configurado con ``--gate``, ``--write-baseline``, ``--json``
        y ``--paths``.
    """
    parser = argparse.ArgumentParser(
        description="Ratchet de excepciones silenciosas (ERR)"
    )
    parser.add_argument("--gate", action="store_true", help="falla si sube un conteo")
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
    return parser


def _emit_json(
    counts: dict[str, int],
    baseline: dict[str, int],
    failures: list[str],
    total: int,
) -> None:
    """Imprime el reporte en JSON estable para CI.

    Args:
        counts: Conteos actuales por tipo.
        baseline: Conteos del baseline.
        failures: Fallos de regresión detectados.
        total: Total de hallazgos actuales.
    """
    payload = {
        "counts": counts,
        "baseline": baseline,
        "failures": failures,
        "total": total,
    }
    print(json.dumps(payload, indent=2, sort_keys=True))


def _emit_text(counts: dict[str, int], baseline: dict[str, int], total: int) -> None:
    """Imprime el reporte legible con conteos actuales y baseline.

    Args:
        counts: Conteos actuales por tipo.
        baseline: Conteos del baseline.
        total: Total de hallazgos actuales.
    """
    print(
        f"Excepciones silenciosas: {total} hallazgos "
        f"(baseline {sum(baseline.values())})"
    )
    for kind in SILENT_KINDS:
        print(
            f"  {kind:<12} actual={counts.get(kind, 0):<4} "
            f"baseline={baseline.get(kind, 0)}"
        )


def main(argv: list[str] | None = None) -> int:
    """Entrypoint del ratchet de excepciones silenciosas.

    Args:
        argv: Argumentos CLI (``None`` usa ``sys.argv``).

    Returns:
        Exit 0 si no hay regresiones (o sin ``--gate``), 1 si hay regresión.
    """
    args = _build_parser().parse_args(argv)
    findings = scan_paths(args.paths, root=ROOT)
    counts = count_by_kind(findings)
    if args.write_baseline:
        write_baseline(BASELINE_PATH, counts)
    baseline = load_baseline(BASELINE_PATH)
    failures = evaluate(counts, baseline)
    total = sum(counts.values())
    if args.json:
        _emit_json(counts, baseline, failures, total)
    else:
        _emit_text(counts, baseline, total)
    if failures and args.gate:
        print("\nGATE EXCEPT: FAIL", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
