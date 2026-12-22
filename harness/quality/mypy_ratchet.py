"""Ratchet de deuda de tipos mypy por paquete (SP-15).

WHAT: parsea la salida de mypy con flags fijos, agrupa los errores por
paquete de primer nivel bajo ``harness/`` y los compara contra un baseline
versionado. Solo falla si un paquete sube su conteo o si la version de mypy
no coincide con la fijada en el baseline (y en ``uv.lock``).

WHY: CI ejecutaba mypy como informativo (``|| true``) sin tendencia; la deuda
de 1447 errores no-test no tenia dueno ni gate. Con baseline decrease-only la
deuda se acepta y solo se bloquea su crecimiento.

WHERE: ``harness/quality/mypy_ratchet.py`` (logica pura) y
``scripts/check_mypy_ratchet.py`` (CLI + gate).

Coste: O(E) para parsear E lineas de error; el coste dominante es mypy.
"""

from __future__ import annotations

import json
import re
import tomllib
from collections import Counter
from collections.abc import Mapping
from pathlib import Path

from harness.quality.ratchet import evaluate_increase

#: Argumentos fijos de mypy (determinismo entre locales y CI).
MYPY_FLAGS: tuple[str, ...] = (
    "harness",
    "-n",
    "4",
    "--exclude",
    "harness/tests",
    "--ignore-missing-imports",
    "--follow-imports=silent",
    "--no-error-summary",
    "--show-error-codes",
    "--no-pretty",
)

#: Paquete clave para modulos en la raiz de ``harness/``.
ROOT_PACKAGE = "harness/_root"

_ERROR_RE = re.compile(r"^(?P<path>.+?\.py):\d+: error:")
_VERSION_RE = re.compile(r"mypy\s+(?P<version>\d+\.\d+(?:\.\d+)?)")


def package_for(path: str) -> str:
    """Deriva la clave ``harness/<paquete>`` de una ruta de mypy.

    Args:
        path: Ruta reportada por mypy (con ``/`` o ``\\``).

    Returns:
        ``harness/<paquete>`` o ``harness/_root`` para modulos raiz; cadena
        vacia si la ruta no pertenece a ``harness/``.
    """
    normalized = path.replace("\\", "/").lstrip("./")
    if not normalized.startswith("harness/"):
        return ""
    parts = normalized.split("/")
    if len(parts) <= 2:
        return ROOT_PACKAGE
    return f"harness/{parts[1]}"


def parse_errors(output: str) -> dict[str, int]:
    """Cuenta errores mypy por paquete a partir de su salida.

    Args:
        output: Salida combinada de mypy (stdout + stderr).

    Returns:
        Mapa ordenado paquete -> numero de errores. Las rutas fuera de
        ``harness/`` se ignoran.
    """
    counter: Counter[str] = Counter()
    for line in output.splitlines():
        match = _ERROR_RE.match(line.strip())
        if match is None:
            continue
        package = package_for(match.group("path"))
        if package:
            counter[package] += 1
    return dict(sorted(counter.items()))


def parse_version(output: str) -> str:
    """Extrae la version de mypy de la salida de ``mypy --version``.

    Args:
        output: Texto tipo ``mypy 2.3.1 (compiled: yes)``.

    Returns:
        Version ``X.Y`` o ``X.Y.Z``; vacia si no se reconoce.
    """
    match = _VERSION_RE.search(output)
    return match.group("version") if match else ""


def locked_version(lock_path: Path) -> str:
    """Lee la version de mypy fijada en ``uv.lock``.

    Args:
        lock_path: Ruta del ``uv.lock``.

    Returns:
        Version fijada o cadena vacia si no aparece o el lock es ilegible.
    """
    try:
        data = tomllib.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    packages = data.get("package", [])
    if not isinstance(packages, list):
        return ""
    for entry in packages:
        if isinstance(entry, dict) and entry.get("name") == "mypy":
            return str(entry.get("version", ""))
    return ""


def load_baseline(path: Path) -> tuple[dict[str, int], str]:
    """Carga el baseline de mypy (conteos y version de mypy).

    Args:
        path: Ruta del JSON de baseline.

    Returns:
        ``(counts, mypy_version)``. Sin archivo o invalido devuelve
        ``({}, "")``.
    """
    if not path.exists():
        return {}, ""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, ""
    if not isinstance(payload, dict):
        return {}, ""
    raw_counts = payload.get("counts", {})
    counts = (
        {str(key): int(value) for key, value in raw_counts.items()}
        if isinstance(raw_counts, dict)
        else {}
    )
    version = str(payload.get("mypy_version", ""))
    return dict(sorted(counts.items())), version


def write_baseline(path: Path, counts: Mapping[str, int], mypy_version: str) -> None:
    """Escribe el baseline de mypy con conteos ordenados y version.

    Args:
        path: Ruta de salida.
        counts: Conteos actuales por paquete.
        mypy_version: Version de mypy con la que se genero.
    """
    payload = {
        "counts": dict(sorted(counts.items())),
        "mypy_version": mypy_version,
    }
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def evaluate(
    counts: Mapping[str, int],
    baseline: Mapping[str, int],
    *,
    current_version: str = "",
    baseline_version: str = "",
) -> list[str]:
    """Evalua regresiones de errores mypy y drift de version.

    Args:
        counts: Conteos actuales por paquete.
        baseline: Conteos aceptados por paquete.
        current_version: Version de mypy instalada.
        baseline_version: Version registrada al generar el baseline.

    Returns:
        Lista de fallos; vacia si no hay regresiones ni drift de version.
    """
    failures = evaluate_increase(counts, baseline, label="mypy")
    if baseline_version and current_version and baseline_version != current_version:
        failures.append(
            f"mypy: version {current_version} != baseline {baseline_version}"
        )
    return failures
