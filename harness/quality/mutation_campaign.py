"""Campaña de mutación con población cacheada y runner inyectable (SP-17).

WHAT: orquesta generacion -> refresco de poblacion -> ejecucion de mutantes
nuevos -> finalizacion -> reporte. WHY: concentra la logica de cache y
determinismo en el paquete ``harness.quality`` y deja al CLI solo el cableado
de argumentos y dependencias (DI). WHERE: lo consume
``scripts/mutation_population.py``.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from harness.quality.mutation_generator import GeneratedMutant, generate_mutants
from harness.quality.mutation_population import (
    RefreshPlan,
    build_report,
    finalize_records,
    plan_refresh,
)

#: Firma del ejecutor de un mutante (retorna killed/survived).
MutantExecutor = Callable[[GeneratedMutant, tuple[str, ...]], str]
#: Firma del verificador de baseline (lanza si los tests base fallan).
BaselineChecker = Callable[[tuple[str, ...]], None]


@dataclass(frozen=True)
class CampaignOutcome:
    """Resultado inmutable de una corrida de poblacion.

    Attributes:
        records: Poblacion final ordenada (incluye stale).
        report: Reporte JSON con score, cuentas y fallos de umbral.
    """

    records: tuple[dict[str, object], ...]
    report: dict[str, object]


def run_campaign(
    *,
    root: Path,
    files: Sequence[str],
    packages: Sequence[str],
    cached_records: Sequence[Mapping[str, object]],
    package_for: Callable[[str], str],
    tests_for: Callable[[str], tuple[str, ...]],
    run_one: MutantExecutor,
    threshold_for: Callable[[str], float],
    baseline_check: BaselineChecker | None = None,
    workers: int = 1,
) -> CampaignOutcome:
    """Ejecuta una campana con cache (ver ``CampaignOutcome``)."""
    generated, tests_by_file, hashes = _collect_generated(
        root, files, package_for, tests_for
    )
    _check_baselines(tests_by_file, baseline_check)
    plan = _make_plan(files, packages, cached_records, generated, hashes)
    results = _run_pending(plan.pending, tests_by_file, run_one, workers)
    records = finalize_records(plan, results, hashes)
    report = build_report(
        records, packages, threshold_for,
        reused=len(plan.reused), new=len(plan.pending),
    )
    return CampaignOutcome(records=tuple(records), report=report)


def _make_plan(
    files: Sequence[str],
    packages: Sequence[str],
    cached_records: Sequence[Mapping[str, object]],
    generated: Sequence[GeneratedMutant],
    hashes: Mapping[str, str],
) -> RefreshPlan:
    """Selecciona archivos y planifica el refresco de la poblacion.

    Args:
        files: Archivos actuales.
        packages: Paquetes seleccionados.
        cached_records: Poblacion previa.
        generated: Mutantes del codigo actual.
        hashes: Hash de tests por archivo.

    Returns:
        ``RefreshPlan`` con preservados, reutilizados, stale y pendientes.
    """
    selected = _selected_files(files, packages, cached_records)
    return plan_refresh(
        cached_records,
        generated,
        selected_files=selected,
        tests_hash_by_file=hashes,
    )


def tests_hash(root: Path, tests: Sequence[str]) -> str:
    """Calcula un hash estable del contenido de los tests seleccionados.

    Args:
        root: Raiz del repo.
        tests: Rutas de tests relativas a ``root``.

    Returns:
        SHA-256 hexadecimal del nombre y contenido de cada test (ordenado).
    """
    digest = hashlib.sha256()
    for test in sorted(set(tests)):
        digest.update(test.encode("utf-8"))
        digest.update(b"\0")
        path = root / test
        try:
            digest.update(path.read_bytes())
        except OSError:
            digest.update(b"<missing>")
        digest.update(b"\0")
    return digest.hexdigest()


def _selected_files(
    files: Sequence[str],
    packages: Sequence[str],
    cached_records: Sequence[Mapping[str, object]],
) -> set[str]:
    """Incluye archivos actuales y archivos historicos de los paquetes elegidos.

    Args:
        files: Archivos actuales.
        packages: Paquetes seleccionados.
        cached_records: Poblacion previa.

    Returns:
        Conjunto de rutas relativas seleccionadas.
    """
    selected = set(files)
    selected_packages = set(packages)
    for record in cached_records:
        if str(record.get("package", "")) in selected_packages:
            selected.add(str(record.get("file", "")))
    return selected


def _collect_generated(
    root: Path,
    files: Sequence[str],
    package_for: Callable[[str], str],
    tests_for: Callable[[str], tuple[str, ...]],
) -> tuple[list[GeneratedMutant], dict[str, tuple[str, ...]], dict[str, str]]:
    """Genera mutantes y resuelve tests/hashes por archivo.

    Args:
        root: Raiz del repo.
        files: Archivos fuente actuales.
        package_for: Mapea archivo -> paquete.
        tests_for: Mapea archivo -> tests.

    Returns:
        Tupla ``(mutantes, tests_por_archivo, hashes_por_archivo)``.
    """
    generated: list[GeneratedMutant] = []
    tests_by_file: dict[str, tuple[str, ...]] = {}
    hashes: dict[str, str] = {}
    for rel_file in sorted(set(files)):
        path = root / rel_file
        if not path.is_file():
            continue
        source = path.read_text(encoding="utf-8", errors="replace")
        generated.extend(generate_mutants(source, rel_file, package_for(rel_file)))
        tests = tuple(sorted(set(tests_for(rel_file))))
        tests_by_file[rel_file] = tests
        hashes[rel_file] = tests_hash(root, tests)
    return generated, tests_by_file, hashes


def _check_baselines(
    tests_by_file: Mapping[str, tuple[str, ...]],
    baseline_check: BaselineChecker | None,
) -> None:
    """Verifica una sola vez cada conjunto unico de tests no vacio.

    Args:
        tests_by_file: Tests por archivo fuente.
        baseline_check: Verificador inyectado o ``None``.
    """
    if baseline_check is None:
        return
    checked: set[tuple[str, ...]] = set()
    for tests in tests_by_file.values():
        if not tests or tests in checked:
            continue
        baseline_check(tests)
        checked.add(tests)


def _run_pending(
    pending: Sequence[GeneratedMutant],
    tests_by_file: Mapping[str, tuple[str, ...]],
    run_one: MutantExecutor,
    workers: int,
) -> dict[str, str]:
    """Ejecuta los pendientes (sin tests => ``survived``) y los mapea por id.

    Args:
        pending: Mutantes nuevos a ejecutar.
        tests_by_file: Tests por archivo fuente.
        run_one: Ejecutor de un mutante.
        workers: Numero de hilos.

    Returns:
        Mapa ``mutant.id -> killed|survived``.
    """
    def evaluate(mutant: GeneratedMutant) -> tuple[str, str]:
        """Ejecuta un mutante o lo declara sobreviviente si no hay tests."""
        tests = tests_by_file.get(mutant.file, ())
        if not tests:
            return mutant.id, "survived"
        return mutant.id, run_one(mutant, tests)

    if workers <= 1 or len(pending) <= 1:
        return dict(evaluate(mutant) for mutant in pending)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return dict(pool.map(evaluate, pending))


__all__ = ["CampaignOutcome", "run_campaign", "tests_hash"]
