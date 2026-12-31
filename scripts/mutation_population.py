"""mutation_population.py — campaña de mutación long-standing con caché (SP-17).

WHAT: genera mutantes AST deterministas de los paquetes indicados, reutiliza
los resultados cacheados de mutantes cuyo id y hash de tests siguen vigentes,
ejecuta solo los nuevos en subprocesos aislados (sin ``fork``, compatible con
Windows nativo) y marca ``stale`` los que ya no existen en el código actual.
La población se persiste en JSON versionado y el score se compara con los
umbrales por paquete de ``scripts/mutation_scope.py``.

Uso:
    python scripts/mutation_population.py --packages harness/kernel --json
    python scripts/mutation_population.py --packages harness/kernel --gate
    python scripts/mutation_population.py --all-core --max-workers 4

Exit: 0 = corrida completada sin fallos de umbral (o sin --gate);
1 = umbral incumplido con --gate; 2 = error de argumentos, población o
baseline rojo.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping
from functools import partial
from pathlib import Path
from typing import cast

#: Raiz del repo en sys.path[1] (SEG: nunca index 0) para importar harness.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(1, str(ROOT))

from harness.quality.mutation_campaign import run_campaign
from harness.quality.mutation_population import load_population, write_population
from harness.quality.mutation_runner import run_baseline, run_mutant
from scripts import mutation_scope as scope

#: Ruta por defecto de la poblacion versionada.
POPULATION_PATH = ROOT / "scripts" / "mutation_population.json"

_EXIT_OK = 0
_EXIT_GATE_FAIL = 1
_EXIT_ERROR = 2


def _build_parser() -> argparse.ArgumentParser:
    """Construye el parser de la CLI de población de mutantes.

    Returns:
        Parser con paquetes, población, workers, timeout, gate y json.
    """
    parser = argparse.ArgumentParser(
        description="Mutacion long-standing con cache (SP-17, Windows-ready).",
    )
    parser.add_argument(
        "--packages",
        nargs="+",
        default=list(scope.CORE_PACKAGES),
        metavar="PKG",
        help="paquetes a mutar (default: kernel + domain)",
    )
    parser.add_argument(
        "--all-core",
        action="store_true",
        help="muta kernel + domain (alias explicito de CORE_PACKAGES)",
    )
    parser.add_argument(
        "--population",
        default=str(POPULATION_PATH),
        help="ruta del JSON de poblacion (default: scripts/mutation_population.json)",
    )
    parser.add_argument(
        "--max-workers",
        type=int,
        default=1,
        help="subprocesos de mutantes en paralelo (default: 1)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=20.0,
        help="timeout por mutante en segundos (default: 20)",
    )
    parser.add_argument(
        "--gate",
        action="store_true",
        help="devuelve exit 1 si algun paquete no alcanza su umbral",
    )
    parser.add_argument("--json", action="store_true", help="salida JSON")
    return parser


def _validate_args(args: argparse.Namespace) -> str | None:
    """Valida argumentos numéricos y devuelve error legible o ``None``.

    Args:
        args: Argumentos parseados.

    Returns:
        Mensaje WHAT/WHY/WHERE o ``None`` si son válidos.
    """
    if args.max_workers < 1:
        return (
            "WHAT: --max-workers debe ser >= 1 | WHY: sin workers no se ejecuta "
            "ningun mutante | WHERE: --max-workers"
        )
    if args.timeout <= 0:
        return (
            "WHAT: --timeout debe ser > 0 | WHY: sin tiempo no hay medicion | "
            "WHERE: --timeout"
        )
    return None


def _select_packages(args: argparse.Namespace) -> tuple[str, ...]:
    """Resuelve los paquetes solicitados (con ``--all-core``).

    Args:
        args: Argumentos parseados.

    Returns:
        Tupla ordenada de paquetes sin duplicados.
    """
    packages = (
        tuple(scope.CORE_PACKAGES) if args.all_core else tuple(args.packages)
    )
    return tuple(sorted(set(packages)))


def _mutable_files(packages: tuple[str, ...]) -> list[str]:
    """Lista los archivos mutables (no Protocol ni ``__init__``) de paquetes.

    Args:
        packages: Paquetes seleccionados.

    Returns:
        Rutas relativas ordenadas.
    """
    files = scope.files_for_packages(packages, root=ROOT)
    return [item for item in files if scope.is_mutable_source(ROOT / item)]


def _render_human(report: Mapping[str, object]) -> str:
    """Renderiza el reporte de población en texto legible.

    Args:
        report: Reporte de ``build_report``.

    Returns:
        Texto con score global y una línea por paquete.
    """
    packages = cast(Mapping[str, Mapping[str, object]], report["packages"])
    counts = (
        f"reused={report['reused']} new={report['new']} "
        f"stale={report['stale']} score={report['score']}"
    )
    lines = [f"mutacion long-standing: {counts}"]
    for name, data in packages.items():
        lines.append(
            f"  {name}: score={data['score']} threshold={data['threshold']} "
            f"killed={data['killed']} survived={data['survived']} "
            f"stale={data['stale']} passed={data['passed']}"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada de la CLI de población de mutantes.

    Args:
        argv: Argumentos CLI (``None`` usa ``sys.argv``).

    Returns:
        0 correcto, 1 umbral incumplido con --gate, 2 error de entrada o
        ejecución (baseline rojo, población ilegible).
    """
    args = _build_parser().parse_args(argv)
    error = _validate_args(args)
    if error is not None:
        print(error, file=sys.stderr)
        return _EXIT_ERROR
    population_path = Path(args.population)
    try:
        cached = load_population(population_path)
    except (ValueError, TypeError) as exc:
        print(str(exc), file=sys.stderr)
        return _EXIT_ERROR
    packages = _select_packages(args)
    files = _mutable_files(packages)
    tests_root = ROOT / scope.TESTS_ROOT

    def tests_for(rel_file: str) -> tuple[str, ...]:
        """Devuelve los tests que cubren ``rel_file`` como tupla ordenada."""
        return tuple(scope.find_tests(rel_file, tests_root, root=ROOT))
    run_one = partial(run_mutant, root=ROOT, timeout=args.timeout)
    baseline = partial(run_baseline, root=ROOT, timeout=max(args.timeout, 60.0))
    try:
        outcome = run_campaign(
            root=ROOT,
            files=files,
            packages=packages,
            cached_records=cached,
            package_for=scope.package_for,
            tests_for=tests_for,
            run_one=run_one,
            threshold_for=scope.threshold_for,
            baseline_check=baseline,
            workers=args.max_workers,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return _EXIT_ERROR
    write_population(population_path, outcome.records)
    if args.json:
        print(json.dumps(outcome.report, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(_render_human(outcome.report))
    failures = cast(list[str], outcome.report.get("failures", []))
    if args.gate and failures:
        print("GATE MUTATION: FAIL", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        return _EXIT_GATE_FAIL
    return _EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
