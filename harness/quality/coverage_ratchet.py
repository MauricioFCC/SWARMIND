"""Ratchet de cobertura por paquete sobre el JSON de coverage.py (SP-16).

WHAT: agrega el reporte JSON de cobertura (``pytest --cov-report=json``) por
paquete de primer nivel bajo ``harness/`` y compara cada porcentaje contra
un baseline versionado. Solo falla si un paquete baja de su baseline o si
aparece un paquete nuevo sin baseline.

WHY: el umbral global (``fail_under = 80``) oculta focos rojos
(``harness/db`` 18.93%); un ratchet por paquete hace visible la tendencia y
bloquea su degradacion sin castigar mejoras.

WHERE: ``harness/quality/coverage_ratchet.py`` (logica pura) y
``scripts/check_coverage_ratchet.py`` (CLI + gate).

Coste: O(F) para F archivos del reporte; solo stdlib.
"""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from harness.quality.mypy_ratchet import ROOT_PACKAGE


def package_for(path: str) -> str:
    """Deriva ``harness/<paquete>`` de una ruta del reporte de cobertura.

    Args:
        path: Ruta del archivo (``/`` o ``\\``).

    Returns:
        Clave del paquete o cadena vacia si la ruta no esta bajo ``harness/``.
    """
    normalized = path.replace("\\", "/").lstrip("./")
    if not normalized.startswith("harness/"):
        return ""
    parts = normalized.split("/")
    return ROOT_PACKAGE if len(parts) <= 2 else f"harness/{parts[1]}"


def _percent(covered: int, statements: int) -> float:
    """Calcula porcentaje redondeado a dos decimales sin division por cero.

    Args:
        covered: Lineas cubiertas.
        statements: Lineas ejecutables.

    Returns:
        Porcentaje (100.0 si no hay sentencias).
    """
    if statements <= 0:
        return 100.0
    return round(covered / statements * 100.0, 2)


def aggregate(files: Mapping[str, Any]) -> dict[str, float]:
    """Agrega cobertura porcentual por paquete a partir de ``files``.

    Args:
        files: Mapa archivo -> entrada con ``summary`` (formato coverage.py).

    Returns:
        Mapa ordenado paquete -> porcentaje cubierto.
    """
    covered: defaultdict[str, int] = defaultdict(int)
    statements: defaultdict[str, int] = defaultdict(int)
    for path, entry in files.items():
        package = package_for(str(path))
        if not package or not isinstance(entry, Mapping):
            continue
        summary = entry.get("summary", {})
        if not isinstance(summary, Mapping):
            continue
        covered[package] += int(summary.get("covered_lines", 0))
        statements[package] += int(summary.get("num_statements", 0))
    return {
        package: _percent(covered[package], statements[package])
        for package in sorted(statements)
    }


def load_report(path: Path) -> dict[str, Any]:
    """Lee y valida el JSON de cobertura generado por coverage.py.

    Args:
        path: Ruta del reporte ``coverage.json``.

    Returns:
        Diccionario del reporte con clave ``files``.

    Raises:
        ValueError: Si el archivo falta o no es JSON valido.
        TypeError: Si el JSON no es un objeto con clave ``files`` de tipo dict.
    """
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"no se puede leer el reporte {path}: {exc}") from exc
    except ValueError as exc:
        raise ValueError(f"reporte JSON invalido {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise TypeError(f"reporte {path} no es un objeto JSON")
    if not isinstance(payload.get("files"), dict):
        raise TypeError(f"reporte {path} sin clave 'files'")
    return payload


def load_baseline(path: Path) -> dict[str, float]:
    """Carga el baseline de cobertura por paquete.

    Args:
        path: Ruta del baseline JSON.

    Returns:
        Mapa paquete -> porcentaje; vacio si falta o es invalido.
    """
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(payload, dict):
        return {}
    try:
        return {str(key): float(value) for key, value in sorted(payload.items())}
    except (TypeError, ValueError):
        return {}


def write_baseline(path: Path, counts: Mapping[str, float]) -> None:
    """Escribe el baseline de cobertura de forma determinista.

    Args:
        path: Ruta de salida.
        counts: Porcentajes por paquete.
    """
    payload = {key: round(float(value), 2) for key, value in sorted(counts.items())}
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def evaluate(
    current: Mapping[str, float],
    baseline: Mapping[str, float],
) -> list[str]:
    """Compara porcentajes de cobertura contra el baseline.

    Un descenso estricto falla; un paquete nuevo sin baseline tambien falla.
    Los paquetes que desaparecen del reporte no fallan (deuda eliminada).

    Args:
        current: Cobertura actual por paquete.
        baseline: Cobertura aceptada por paquete.

    Returns:
        Lista de fallos legibles; vacia si no hay regresiones.
    """
    failures: list[str] = []
    for package, value in sorted(current.items()):
        if package not in baseline:
            failures.append(f"{package}: paquete nuevo sin baseline ({value:.2f}%)")
        elif value < baseline[package]:
            failures.append(
                f"{package}: {baseline[package]:.2f}% -> {value:.2f}%"
            )
    return failures
