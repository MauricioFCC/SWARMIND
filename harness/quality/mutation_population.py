"""Poblacion long-standing de mutantes: cache, invalidacion y score (SP-17).

WHAT: mantiene un JSON versionado con los mutantes generados por archivo y su
estado (``killed``/``survived``/``stale``). Al refrescar, reutiliza los
resultados de mutantes cuyo id sigue existiendo y cuyo hash de tests no cambio;
los que ya no existen en el codigo actual se marcan ``stale`` y no cuentan en
el score. WHY: evita recalcular todos los mutantes en cada corrida y mantiene
la relevancia de la poblacion (Ojdanic et al., arXiv:2212.11762). WHERE: lo
consumen ``harness.quality.mutation_campaign`` y
``scripts/mutation_population.py``.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from harness.quality.mutation_generator import GeneratedMutant

#: Version del esquema JSON de la poblacion.
POPULATION_SCHEMA_VERSION = 1

#: Estados validos de un mutante en la poblacion.
ACTIVE_STATUSES = frozenset({"killed", "survived"})
STALE_STATUS = "stale"
VALID_STATUSES = frozenset({"killed", "survived", "stale"})


@dataclass(frozen=True)
class RefreshPlan:
    """Resultado de planificar un refresco de poblacion.

    Attributes:
        preserved: Registros de archivos no seleccionados (intactos).
        reused: Registros activos reutilizados desde cache.
        stale: Registros de archivos seleccionados que ya no existen.
        pending: Mutantes generados que deben ejecutarse.
    """

    preserved: tuple[dict[str, object], ...]
    reused: tuple[dict[str, object], ...]
    stale: tuple[dict[str, object], ...]
    pending: tuple[GeneratedMutant, ...]


def load_population(path: Path) -> list[dict[str, object]]:
    """Carga los registros de una poblacion JSON versionada.

    Args:
        path: Ruta del archivo de poblacion.

    Returns:
        Lista de registros; vacia si el archivo no existe.

    Raises:
        ValueError: Si el JSON es invalido, falta ``schema_version``/``mutants``
            o la version no coincide.
        TypeError: Si el payload no es un objeto o ``mutants`` no es lista.
    """
    if not path.is_file():
        return []
    payload = _read_payload(path)
    records = payload.get("mutants")
    if not isinstance(records, list):
        raise TypeError(
            "mutation_population | WHAT=mutants_no_lista | "
            f"WHY=tipo={type(records).__name__} | WHERE=load_population"
        )
    for record in records:
        _validate_record(record)
    return [dict(record) for record in records]


def _read_payload(path: Path) -> dict[str, object]:
    """Lee y valida la cabecera del JSON de poblacion."""
    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(
            "mutation_population | WHAT=poblacion_ilegible | "
            f"WHY={exc} | WHERE=load_population | path={path}"
        ) from exc
    if not isinstance(payload, dict):
        raise TypeError(
            "mutation_population | WHAT=poblacion_no_dict | "
            f"WHY=tipo={type(payload).__name__} | WHERE=load_population"
        )
    if payload.get("schema_version") != POPULATION_SCHEMA_VERSION:
        raise ValueError(
            "mutation_population | WHAT=version_invalida | "
            f"WHY=esperada={POPULATION_SCHEMA_VERSION} | "
            f"recibida={payload.get('schema_version')!r} | "
            "WHERE=load_population"
        )
    return payload


def write_population(path: Path, records: Sequence[Mapping[str, object]]) -> None:
    """Persiste la poblacion ordenada y con ``schema_version``.

    Args:
        path: Ruta destino (crea directorios padre).
        records: Registros de mutantes a guardar.
    """
    ordered = sorted((dict(record) for record in records), key=_record_sort_key)
    payload = {
        "schema_version": POPULATION_SCHEMA_VERSION,
        "mutants": ordered,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def plan_refresh(
    cached_records: Sequence[Mapping[str, object]],
    generated: Sequence[GeneratedMutant],
    *,
    selected_files: set[str],
    tests_hash_by_file: Mapping[str, str],
) -> RefreshPlan:
    """Decide que mutantes se reutilizan, marcan ``stale`` o se ejecutan."""
    preserved, cached_selected = _partition_cached(cached_records, selected_files)
    reused, stale = _classify_cached(
        cached_selected, {mutant.id for mutant in generated}, tests_hash_by_file
    )
    reused_ids = {str(record["id"]) for record in reused}
    pending = tuple(m for m in generated if m.id not in reused_ids)
    return RefreshPlan(
        preserved=tuple(preserved),
        reused=tuple(reused),
        stale=tuple(stale),
        pending=pending,
    )


def _partition_cached(
    cached_records: Sequence[Mapping[str, object]], selected_files: set[str]
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Separa la cache entre archivos preservados y seleccionados.

    Args:
        cached_records: Poblacion previa.
        selected_files: Rutas relativas de los archivos refrescados.

    Returns:
        Tupla ``(preserved, cached_selected)`` como listas de dicts.
    """
    preserved: list[dict[str, object]] = []
    selected: list[dict[str, object]] = []
    for record in cached_records:
        target = selected if str(record.get("file", "")) in selected_files else preserved
        target.append(dict(record))
    return preserved, selected


def finalize_records(
    plan: RefreshPlan,
    results: Mapping[str, str],
    tests_hash_by_file: Mapping[str, str],
) -> list[dict[str, object]]:
    """Combina el plan con los resultados de ejecucion en registros finales.

    Args:
        plan: Plan de refresco.
        results: Mapa ``mutant.id -> killed|survived``.
        tests_hash_by_file: Hash de tests por archivo fuente.

    Returns:
        Lista ordenada de registros persistibles.

    Raises:
        ValueError: Si falta el resultado de un mutante pendiente o el estado
            no es ``killed``/``survived``.
    """
    records: list[dict[str, object]] = [
        *plan.preserved,
        *plan.reused,
        *plan.stale,
    ]
    records.extend(
        _pending_record(mutant, results, tests_hash_by_file)
        for mutant in plan.pending
    )
    return sorted(records, key=_record_sort_key)


def _pending_record(
    mutant: GeneratedMutant,
    results: Mapping[str, str],
    tests_hash_by_file: Mapping[str, str],
) -> dict[str, object]:
    """Construye el registro final de un mutante pendiente.

    Args:
        mutant: Mutante ejecutado.
        results: Mapa ``mutant.id -> killed|survived``.
        tests_hash_by_file: Hash de tests por archivo fuente.

    Returns:
        Registro persistible con ``status`` y ``tests_hash``.

    Raises:
        ValueError: Si falta el resultado o el estado no es valido.
    """
    status = results.get(mutant.id)
    if status not in ACTIVE_STATUSES:
        raise ValueError(
            "mutation_population | WHAT=resultado_invalido | "
            f"WHY=mutant={mutant.id} status={status!r} | "
            "WHERE=finalize_records"
        )
    record = mutant.metadata()
    record["status"] = status
    record["tests_hash"] = tests_hash_by_file.get(mutant.file, "")
    return record


def build_report(
    records: Sequence[Mapping[str, object]],
    packages: Sequence[str],
    threshold_for: Callable[[str], float],
    *,
    reused: int = 0,
    new: int = 0,
) -> dict[str, object]:
    """Construye el reporte JSON con score por paquete y fallos de umbral."""
    selected = set(packages)
    relevant = [
        record for record in records if str(record.get("package", "")) in selected
    ]
    by_package: dict[str, dict[str, object]] = {}
    failures: list[str] = []
    for package in sorted(selected):
        stats, failure = _package_report(
            relevant, package, float(threshold_for(package))
        )
        by_package[package] = stats
        if failure is not None:
            failures.append(failure)
    return _report_payload(by_package, failures, reused=reused, new=new)


def _package_report(
    relevant: Sequence[Mapping[str, object]], package: str, threshold: float
) -> tuple[dict[str, object], str | None]:
    """Resume un paquete y evalua su umbral.

    Args:
        relevant: Registros de los paquetes seleccionados.
        package: Paquete a resumir.
        threshold: Umbral minimo de score.

    Returns:
        Tupla ``(stats, failure)``; ``failure`` es ``None`` si pasa o no hay
        mutantes activos.
    """
    stats = _package_stats(relevant, package)
    raw_score = stats["score"]
    score = None if raw_score is None else _as_float(raw_score)
    passed = True if score is None else score >= threshold
    stats.update({"threshold": round(threshold, 4), "passed": passed})
    failure = (
        f"{package}: mutation score {score:.1%} < {threshold:.0%}"
        if not passed and score is not None
        else None
    )
    return stats, failure


def _report_payload(
    by_package: Mapping[str, Mapping[str, object]],
    failures: Sequence[str],
    *,
    reused: int,
    new: int,
) -> dict[str, object]:
    """Agrega los totales globales y devuelve el dict del reporte."""
    killed = sum(_as_int(item["killed"]) for item in by_package.values())
    survived = sum(_as_int(item["survived"]) for item in by_package.values())
    stale = sum(_as_int(item["stale"]) for item in by_package.values())
    total_active = killed + survived
    return {
        "schema_version": POPULATION_SCHEMA_VERSION,
        "packages": dict(by_package),
        "killed": killed,
        "survived": survived,
        "reused": int(reused),
        "new": int(new),
        "stale": stale,
        "score": round(killed / total_active, 4) if total_active else None,
        "failures": list(failures),
    }


def _classify_cached(
    cached: Sequence[Mapping[str, object]],
    current_ids: set[str],
    tests_hash_by_file: Mapping[str, str],
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Separa cache seleccionado en reutilizables y obsoletos (stale).

    Args:
        cached: Registros de archivos seleccionados.
        current_ids: Ids generados del codigo actual.
        tests_hash_by_file: Hash de tests por archivo.

    Returns:
        Tupla ``(reused, stale)``.
    """
    reused: list[dict[str, object]] = []
    stale: list[dict[str, object]] = []
    for record in cached:
        record_id = str(record.get("id", ""))
        if record_id not in current_ids:
            stale.append({**record, "status": STALE_STATUS, "reason": "source_changed"})
            continue
        current_hash = tests_hash_by_file.get(str(record.get("file", "")), "")
        if (
            record.get("status") in ACTIVE_STATUSES
            and record.get("tests_hash") == current_hash
        ):
            reused.append(dict(record))
    return reused, stale


def _package_stats(
    records: Sequence[Mapping[str, object]], package: str
) -> dict[str, object]:
    """Calcula conteos y score de un paquete (stale excluido del score).

    Args:
        records: Registros relevantes (todos los paquetes seleccionados).
        package: Paquete a resumir.

    Returns:
        Dict con ``killed``, ``survived``, ``stale`` y ``score``.
    """
    counts: dict[str, int] = {"killed": 0, "survived": 0, STALE_STATUS: 0}
    for record in records:
        if record.get("package") == package:
            status = str(record.get("status", ""))
            if status in counts:
                counts[status] += 1
    active = counts["killed"] + counts["survived"]
    result: dict[str, object] = dict(counts)
    result["score"] = round(counts["killed"] / active, 4) if active else None
    return result


def _validate_record(record: object) -> None:
    """Valida la forma minima de un registro de mutante.

    Args:
        record: Elemento leido del JSON.

    Raises:
        TypeError: Si no es dict o le faltan campos/estado invalido.
    """
    if not isinstance(record, dict):
        raise TypeError(
            "mutation_population | WHAT=registro_no_dict | "
            f"WHY=tipo={type(record).__name__} | WHERE=load_population"
        )
    for key in ("id", "file", "package", "line", "operator", "status"):
        if key not in record:
            raise TypeError(
                "mutation_population | WHAT=campo_faltante | "
                f"WHY={key} | WHERE=load_population"
            )
    status = record.get("status")
    if status not in VALID_STATUSES:
        raise ValueError(
            "mutation_population | WHAT=estado_invalido | "
            f"WHY={status!r} | WHERE=load_population"
        )


def _as_int(value: object) -> int:
    """Convierte un valor numerico del JSON a ``int`` de forma segura.

    Args:
        value: Valor ``int``, ``float``, ``str`` o ``None``.

    Returns:
        Entero convertido o ``0`` si no es convertible.
    """
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0


def _as_float(value: object) -> float:
    """Convierte un valor numerico del JSON a ``float`` de forma segura.

    Args:
        value: Valor ``int``, ``float`` o ``str`` convertible.

    Returns:
        Flotante convertido o ``0.0`` si no es convertible.
    """
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return 0.0
    return 0.0


def _record_sort_key(
    record: Mapping[str, object],
) -> tuple[str, int, int, str, str]:
    """Clave de orden determinista para registros de mutantes.

    Args:
        record: Registro con metadatos del mutante.

    Returns:
        Tupla ordenable por archivo, linea, columna, operador e id.
    """
    return (
        str(record.get("file", "")),
        _as_int(record.get("line", 0)),
        _as_int(record.get("col", 0)),
        str(record.get("operator", "")),
        str(record.get("id", "")),
    )


__all__ = [
    "ACTIVE_STATUSES",
    "POPULATION_SCHEMA_VERSION",
    "STALE_STATUS",
    "VALID_STATUSES",
    "RefreshPlan",
    "build_report",
    "finalize_records",
    "load_population",
    "plan_refresh",
    "write_population",
]
