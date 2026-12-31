"""Mapa modulo -> tests basado en el grafo de imports AST (SP-21).

WHAT: para cada modulo no-test bajo ``harness/`` calcula:
    - ``tests_directos``: archivos de test que importan el modulo (AST).
    - ``tests_por_import``: tests que lo alcanzan de forma transitiva via
      otros modulos importados (integracion).
    - ``sin_cobertura``: True si no hay test directo ni por import.

WHY: el heuristica previa (stem del modulo en el nombre del test) dejaba 67
modulos sin cobertura aparente y no veia tests de integracion. El grafo AST
distingue cobertura real de coincidencia de nombres y permite un gate para
modulos nuevos sin test.

WHERE: ``harness/quality/module_test_map.py`` (logica) y
``scripts/module_test_map.py`` (CLI + gate).

Coste: O(A + T * M) con A nodos AST, T tests y M modulos; stdlib.
"""

from __future__ import annotations

import ast
import json
import logging
from collections import defaultdict
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

#: Directorios ignorados al recorrer el arbol.
SKIP_DIRS: frozenset[str] = frozenset(
    {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache"}
)

#: Subarbol donde viven los tests.
TESTS_DIR = "harness/tests"


def module_name(path: Path, root: Path) -> str:
    """Convierte una ruta Python en nombre de modulo punteado.

    Args:
        path: Archivo ``.py``.
        root: Raiz del repo.

    Returns:
        Nombre tipo ``harness.pkg.mod`` (sin ``__init__`` final).
    """
    rel = path.relative_to(root).as_posix()
    rel = rel.removesuffix(".py")
    rel = rel.removesuffix("/__init__")
    return rel.replace("/", ".")


def _iter_python(root: Path, base: Path) -> list[Path]:
    """Lista archivos ``.py`` ordenados bajo una raiz, sin directorios ignorados.

    Args:
        root: Raiz del repo.
        base: Directorio a recorrer.

    Returns:
        Lista ordenada de rutas.
    """
    if not base.is_dir():
        return []
    files = [
        path
        for path in base.rglob("*.py")
        if not any(part in SKIP_DIRS for part in path.relative_to(root).parts)
    ]
    return sorted(files)


def _harness_with_parents(name: str) -> set[str]:
    """Devuelve ``name`` y sus prefijos si pertenece a ``harness``.

    Args:
        name: Nombre de modulo punteado.

    Returns:
        Conjunto de nombres de modulo (vacio si no es de ``harness``).
    """
    if name != "harness" and not name.startswith("harness."):
        return set()
    parts = name.split(".")
    return {".".join(parts[:index]) for index in range(1, len(parts) + 1)}


def _resolve_from(node: ast.ImportFrom, module: str, is_package: bool) -> str:
    """Resuelve el modulo base de un ``ImportFrom`` (absoluto o relativo).

    Args:
        node: Nodo ``ImportFrom``.
        module: Modulo que contiene el import.
        is_package: True si el archivo es ``__init__.py``.

    Returns:
        Modulo base punteado o cadena vacia.
    """
    if node.level == 0:
        return node.module or ""
    parts = module.split(".")
    package = parts if is_package else parts[:-1]
    drop = node.level - 1
    if drop > 0:
        package = package[: max(0, len(package) - drop)]
    base = ".".join(package)
    if node.module:
        return f"{base}.{node.module}" if base else node.module
    return base


def _names_from_node(node: ast.AST, module: str, is_package: bool) -> set[str]:
    """Extrae nombres de modulo ``harness`` de un nodo de import.

    Args:
        node: Nodo AST candidato.
        module: Modulo que contiene el import.
        is_package: True si el archivo es ``__init__.py``.

    Returns:
        Nombres importados (vacio si el nodo no es un import de harness).
    """
    if isinstance(node, ast.Import):
        names: set[str] = set()
        for alias in node.names:
            names |= _harness_with_parents(alias.name)
        return names
    if not isinstance(node, ast.ImportFrom):
        return set()
    base = _resolve_from(node, module, is_package)
    if not base:
        return set()
    names = _harness_with_parents(base)
    for alias in node.names:
        if alias.name != "*":
            names |= _harness_with_parents(f"{base}.{alias.name}")
    return names


def imports_from_source(source: str, module: str, *, is_package: bool = False) -> set[str]:
    """Extrae los modulos de ``harness`` importados por un fuente Python.

    Args:
        source: Codigo fuente.
        module: Nombre del modulo que contiene el codigo.
        is_package: True si el archivo es ``__init__.py``.

    Returns:
        Nombres de modulo importados (incluye padres de paquete). Una
        sintaxis invalida devuelve vacio con warning.
    """
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        logger.warning("module_test_map: %s no parsea (%s)", module, exc.msg)
        return set()
    names: set[str] = set()
    for node in ast.walk(tree):
        names |= _names_from_node(node, module, is_package)
    return names


def _file_imports(path: Path, root: Path) -> set[str]:
    """Lee un archivo y devuelve sus imports de ``harness``.

    Args:
        path: Archivo Python.
        root: Raiz del repo.

    Returns:
        Modulos importados; vacio si no se puede leer.
    """
    try:
        source = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        logger.warning("module_test_map: no se pudo leer %s (%s)", path, exc)
        return set()
    return imports_from_source(
        source, module_name(path, root), is_package=path.name == "__init__.py"
    )


def _closure(start: Iterable[str], graph: Mapping[str, set[str]]) -> set[str]:
    """Calcula el cierre transitivo de imports desde ``start``.

    Args:
        start: Nombres de modulo iniciales.
        graph: Mapa modulo -> modulos que importa.

    Returns:
        Todos los modulos alcanzables (incluye ``start``).
    """
    seen: set[str] = set()
    stack = list(start)
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        stack.extend(graph.get(current, ()))
    return seen


def _direct_map(tests: list[Path], root: Path) -> dict[Path, set[str]]:
    """Calcula los imports directos de cada test.

    Args:
        tests: Archivos de test.
        root: Raiz del repo.

    Returns:
        Mapa ruta de test -> modulos importados directamente.
    """
    return {test: _file_imports(test, root) for test in tests}


def _module_graph(modules: list[Path], root: Path) -> dict[str, set[str]]:
    """Construye el grafo de imports entre modulos no-test.

    Args:
        modules: Archivos no-test.
        root: Raiz del repo.

    Returns:
        Mapa nombre de modulo -> modulos importados.
    """
    return {module_name(path, root): _file_imports(path, root) for path in modules}


def _coverage_indexes(
    direct: Mapping[Path, set[str]],
    known: set[str],
    graph: Mapping[str, set[str]],
) -> tuple[defaultdict[str, set[Path]], defaultdict[str, set[Path]]]:
    """Indexa tests directos y alcanzables por modulo.

    Args:
        direct: Mapa test -> modulos importados.
        known: Modulos no-test conocidos.
        graph: Grafo de imports entre modulos no-test.

    Returns:
        ``(direct_by_module, reachable_by_module)``.
    """
    direct_by_module: defaultdict[str, set[Path]] = defaultdict(set)
    reachable_by_module: defaultdict[str, set[Path]] = defaultdict(set)
    for test, imports in direct.items():
        for name in imports & known:
            direct_by_module[name].add(test)
        for name in _closure(imports, graph) & known:
            reachable_by_module[name].add(test)
    return direct_by_module, reachable_by_module


def _module_entries(
    modules: list[Path],
    root: Path,
    direct_by_module: Mapping[str, set[Path]],
    reachable_by_module: Mapping[str, set[Path]],
) -> dict[str, dict[str, Any]]:
    """Construye la entrada JSON por archivo de modulo.

    Args:
        modules: Archivos no-test.
        root: Raiz del repo.
        direct_by_module: Mapa modulo -> tests directos.
        reachable_by_module: Mapa modulo -> tests que lo alcanzan.

    Returns:
        Mapa ruta relativa -> tests directos, por import y sin_cobertura.
    """
    entries: dict[str, dict[str, Any]] = {}
    for path in modules:
        name = module_name(path, root)
        direct = direct_by_module.get(name, set())
        indirect = reachable_by_module.get(name, set()) - direct
        direct_list = sorted(test.relative_to(root).as_posix() for test in direct)
        indirect_list = sorted(test.relative_to(root).as_posix() for test in indirect)
        entries[path.relative_to(root).as_posix()] = {
            "sin_cobertura": not direct_list and not indirect_list,
            "tests_directos": direct_list,
            "tests_por_import": indirect_list,
        }
    return entries


def _collect_indexes(
    root: Path,
    non_test: list[Path],
) -> tuple[dict[str, set[Path]], dict[str, set[Path]]]:
    """Indexa tests directos y alcanzables por modulo no-test.

    Args:
        root: Raiz del repo.
        non_test: Archivos de modulo no-test.

    Returns:
        ``(direct_by_module, reachable_by_module)``.
    """
    tests = _iter_python(root, root / TESTS_DIR)
    known = {module_name(path, root) for path in non_test}
    graph = _module_graph(non_test, root)
    direct = _direct_map(tests, root)
    direct_idx, reachable_idx = _coverage_indexes(direct, known, graph)
    return dict(direct_idx), dict(reachable_idx)


def build_map(root: Path) -> dict[str, Any]:
    """Construye el mapa completo modulo -> tests por AST imports.

    Args:
        root: Raiz del repo.

    Returns:
        Diccionario JSON estable con ``modules``, ``uncovered`` y ``summary``.
    """
    modules = _iter_python(root, root / "harness")
    non_test = [
        path for path in modules if TESTS_DIR not in path.relative_to(root).as_posix()
    ]
    direct_idx, reachable_idx = _collect_indexes(root, non_test)
    entries = _module_entries(non_test, root, direct_idx, reachable_idx)
    uncovered = sorted(
        path.relative_to(root).as_posix()
        for path in non_test
        if not direct_idx.get(module_name(path, root))
        and not reachable_idx.get(module_name(path, root))
    )
    return {
        "modules": entries,
        "summary": {
            "covered": len(entries) - len(uncovered),
            "modules": len(entries),
            "uncovered": len(uncovered),
        },
        "uncovered": uncovered,
    }


def load_baseline(path: Path) -> list[str]:
    """Carga el baseline de modulos sin cobertura.

    Args:
        path: Ruta del JSON (lista de rutas relativas).

    Returns:
        Lista ordenada; vacia si falta o es invalido.
    """
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(payload, list):
        return []
    return sorted(str(item).replace("\\", "/") for item in payload)


def write_baseline(path: Path, uncovered: Iterable[str]) -> None:
    """Escribe el baseline ordenado de modulos sin cobertura.

    Args:
        path: Ruta de salida.
        uncovered: Rutas relativas de modulos sin cobertura.
    """
    payload = sorted(str(item).replace("\\", "/") for item in uncovered)
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def evaluate_new(uncovered: Iterable[str], baseline: Iterable[str]) -> list[str]:
    """Reporta modulos sin cobertura que no estaban en el baseline.

    Args:
        uncovered: Modulos sin cobertura actuales.
        baseline: Modulos sin cobertura aceptados.

    Returns:
        Fallos legibles para cada modulo nuevo sin test; vacia si no hay.
    """
    accepted = set(baseline)
    return [
        f"{path}: modulo sin test directo ni por import (nuevo, no esta en baseline)"
        for path in sorted(set(uncovered) - accepted)
    ]
