"""Ratchet de deuda de tipos mypy por paquete (SP-15).

WHAT: ejecuta mypy con flags fijos y version del lock, agrupa errores por
paquete de primer nivel bajo ``harness/`` y falla si algun paquete sube
respecto a ``scripts/mypy_baseline.json``.

Uso:
    python scripts/check_mypy_ratchet.py --write-baseline
    python scripts/check_mypy_ratchet.py --gate
    python scripts/check_mypy_ratchet.py --json
    python scripts/check_mypy_ratchet.py --input salida_mypy.txt --gate

Exit: 0 = OK; 1 = regresion (con --gate); 2 = error de ejecucion/uso.

Spec: docs/specs/retrospective-improvement-suite.md (SP-15).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.quality.mypy_ratchet import (
    MYPY_FLAGS,
    evaluate,
    load_baseline,
    locked_version,
    parse_errors,
    parse_version,
    write_baseline,
)

BASELINE_PATH = Path(__file__).with_name("mypy_baseline.json")
LOCK_PATH = ROOT / "uv.lock"


def _build_parser() -> argparse.ArgumentParser:
    """Construye el parser CLI del ratchet de mypy.

    Returns:
        Parser con ``--gate``, ``--write-baseline``, ``--json``, ``--input``
        y ``--baseline``.
    """
    parser = argparse.ArgumentParser(description="Ratchet de deuda mypy por paquete")
    parser.add_argument("--gate", action="store_true", help="falla si un paquete sube")
    parser.add_argument(
        "--write-baseline", action="store_true", help="fija el baseline actual"
    )
    parser.add_argument("--json", action="store_true", help="salida JSON")
    parser.add_argument(
        "--input",
        default=None,
        help="lee salida de mypy ya capturada en vez de ejecutarlo",
    )
    parser.add_argument(
        "--baseline",
        default=str(BASELINE_PATH),
        help="ruta del baseline JSON (default: scripts/mypy_baseline.json)",
    )
    return parser


def _run_mypy() -> tuple[str, int, str]:
    """Ejecuta mypy con flags fijos y detecta su version.

    Returns:
        ``(output, returncode, version)``.
    """
    proc = subprocess.run(
        [sys.executable, "-m", "mypy", *MYPY_FLAGS],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=900,
    )
    version_proc = subprocess.run(
        [sys.executable, "-m", "mypy", "--version"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=60,
    )
    output = f"{proc.stdout}\n{proc.stderr}"
    version = parse_version(f"{version_proc.stdout}\n{version_proc.stderr}")
    return output, proc.returncode, version


def _emit_json(payload: dict[str, object]) -> None:
    """Imprime el reporte JSON estable del ratchet.

    Args:
        payload: Contenido serializable (counts, baseline, failures, total).
    """
    print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))


def _emit_text(
    counts: dict[str, int],
    baseline: dict[str, int],
    version: str,
) -> None:
    """Imprime el reporte legible de conteos actuales y baseline.

    Args:
        counts: Conteos actuales por paquete.
        baseline: Conteos aceptados por paquete.
        version: Version de mypy detectada.
    """
    total = sum(counts.values())
    print(f"Errores mypy (no-test): {total} (baseline {sum(baseline.values())})")
    if version:
        print(f"mypy: {version}")
    for package in sorted(set(counts) | set(baseline)):
        print(
            f"  {package:<28} actual={counts.get(package, 0):<5} "
            f"baseline={baseline.get(package, 0)}"
        )


def _load_output(args: argparse.Namespace) -> tuple[str, str] | None:
    """Obtiene la salida de mypy y su version segun el modo.

    Args:
        args: Argumentos parseados.

    Returns:
        ``(output, version)`` o ``None`` si mypy fallo al ejecutarse.
    """
    if args.input:
        return Path(args.input).read_text(encoding="utf-8", errors="replace"), ""
    output, code, version = _run_mypy()
    if code not in (0, 1):
        print(
            f"WHAT: mypy retorno {code} | WHY: fallo de ejecucion, no de tipos | WHERE: mypy",
            file=sys.stderr,
        )
        return None
    return output, version


def main(argv: list[str] | None = None) -> int:
    """Entrypoint del ratchet mypy.

    Args:
        argv: Argumentos CLI (``None`` usa ``sys.argv``).

    Returns:
        0 OK, 1 regresion con ``--gate``, 2 error de uso/ejecucion.
    """
    args = _build_parser().parse_args(argv)
    baseline_path = Path(args.baseline)
    loaded = _load_output(args)
    if loaded is None:
        return 2
    output, version = loaded
    counts = parse_errors(output)
    if args.write_baseline:
        write_baseline(baseline_path, counts, version)
    baseline, baseline_version = load_baseline(baseline_path)
    failures = evaluate(
        counts,
        baseline,
        current_version=version,
        baseline_version=baseline_version,
    )
    lock_version = locked_version(LOCK_PATH)
    if version and lock_version and version != lock_version:
        failures.append(f"mypy: instalada {version} != uv.lock {lock_version}")
    if args.json:
        _emit_json(
            {
                "baseline": baseline,
                "counts": counts,
                "failures": failures,
                "locked_version": lock_version,
                "mypy_version": version,
                "total": sum(counts.values()),
            }
        )
    else:
        _emit_text(counts, baseline, version)
    if failures and args.gate:
        print("\nGATE MYPY: FAIL", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
