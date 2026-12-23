"""Seleccion incremental de tests por imports (alternativa sin deps a testmon).

WHAT: mapea archivos cambiados (modulos o tests) a los tests que los cubren
usando ``harness.quality.module_test_map.build_map`` (AST, sin cobertura).
WHY: correr la suite completa en cada iteracion cuesta minutos; ``pytest-testmon``
anadiria dependencia y cautela en Python 3.14; el mapa AST ya existe.
WHERE: ``scripts/swarmind.py test --changed``.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from harness.quality.module_test_map import build_map

TESTS_PREFIX = "harness/tests/"


def _normalize(path: str) -> str:
    """Normaliza separador Windows y quita prefijos './'."""
    text = path.replace("\\", "/").strip()
    while text.startswith("./"):
        text = text[2:]
    return text


def select_tests(root: Path, changed: Sequence[str]) -> list[str]:
    """Devuelve los tests afectados por ``changed`` segun imports AST.

    Args:
        root: Raiz del repo.
        changed: Rutas relativas de archivos cambiados.

    Returns:
        Lista ordenada de tests relativos a ``root``; vacia si no hay impacto
        o ningun archivo cambiado mapea a un test.
    """
    files = sorted({_normalize(item) for item in changed if item and item.strip()})
    if not files:
        return []
    modules = build_map(root).get("modules", {})
    selected: set[str] = set()
    for rel in files:
        if _is_test_file(root, rel):
            selected.add(rel)
            continue
        entry = modules.get(rel) if isinstance(modules, dict) else None
        if isinstance(entry, dict):
            selected.update(entry.get("tests_directos", []))
            selected.update(entry.get("tests_por_import", []))
    return sorted(selected)


def _is_test_file(root: Path, rel: str) -> bool:
    """True si ``rel`` es un test existente bajo ``harness/tests``."""
    return (
        rel.startswith(TESTS_PREFIX)
        and rel.endswith(".py")
        and (root / rel).is_file()
    )


def parse_porcelain(output: str) -> list[str]:
    """Extrae rutas cambiadas de ``git status --porcelain``.

    Args:
        output: Salida del comando git.

    Returns:
        Lista ordenada de rutas relativas unicas.
    """
    paths: set[str] = set()
    for line in output.splitlines():
        if len(line) < 4:
            continue
        body = line[3:].strip()
        if " -> " in body:
            body = body.split(" -> ", 1)[1]
        if body:
            paths.add(_normalize(body.strip('"')))
    return sorted(paths)


__all__ = ["parse_porcelain", "select_tests"]
