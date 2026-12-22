"""Utilidades comunes de ratchets (deuda que solo puede bajar).

WHAT: carga y escribe baselines JSON de conteos enteros y compara conteos
actuales contra el baseline reportando solo incrementos.

WHY: SP-13, SP-15, SP-20 y SP-21 repiten el mismo contrato (decrease-only);
centralizarlo evita divergencias de formato y de semantica de fallos.

WHERE: ``harness/quality/ratchet.py``; consumido por los modulos de ratchet
y sus CLIs en ``scripts/``.

Coste: O(K log K) con K claves del baseline; solo stdlib.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from pathlib import Path

logger = logging.getLogger(__name__)


def load_counts(path: Path) -> dict[str, int]:
    """Lee un baseline JSON de conteos enteros.

    Args:
        path: Ruta del archivo de baseline.

    Returns:
        Mapa clave -> conteo; vacio si el archivo no existe o es invalido.
    """
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            logger.warning("ratchet: baseline %s no es un objeto", path)
            return {}
        return {str(key): int(value) for key, value in payload.items()}
    except (OSError, ValueError, TypeError) as exc:
        logger.warning("ratchet: baseline %s invalido (%s)", path, exc)
        return {}


def write_counts(path: Path, counts: Mapping[str, int]) -> None:
    """Escribe un baseline JSON de conteos de forma determinista.

    Args:
        path: Ruta de salida.
        counts: Conteos a persistir.
    """
    payload = dict(sorted(counts.items()))
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def evaluate_increase(
    counts: Mapping[str, int],
    baseline: Mapping[str, int],
    *,
    label: str = "",
) -> list[str]:
    """Compara conteos contra el baseline y reporta solo subidas.

    Args:
        counts: Conteos actuales por clave.
        baseline: Conteos aceptados por clave.
        label: Prefijo opcional para los fallos.

    Returns:
        Fallos legibles ``clave: baseline -> actual (+delta)``; vacio si no
        hay incrementos. Un tipo nuevo con conteo positivo falla.
    """
    failures: list[str] = []
    prefix = f"{label}: " if label else ""
    for key, current in sorted(counts.items()):
        previous = baseline.get(key, 0)
        if current > previous:
            failures.append(
                f"{prefix}{key}: {previous} -> {current} (+{current - previous})"
            )
    return failures
