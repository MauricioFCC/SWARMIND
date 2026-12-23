"""auto_fix_all docstrings — agregado de docstrings faltantes.

Extraccion mecanica del modulo original
``harness/scripts/auto_fix_all.py`` (sin cambios de logica ni firmas).
"""
from __future__ import annotations

import ast
import logging
import re

logger = logging.getLogger("harness.scripts.auto_fix_all")


# =============================================================================
# 3. Missing docstrings
# =============================================================================

SIMPLE_DOCSTRINGS: dict[str, str] = {
    "__init__": """Inicializa la instancia de la clase.""",
    "__str__": """Retorna representacion en string del objeto.""",
    "__repr__": """Retorna representacion oficial del objeto.""",
    "__len__": """Retorna la longitud del objeto.""",
    "__iter__": """Itera sobre los elementos del objeto.""",
    "__contains__": """Verifica si un elemento esta contenido.""",
}

def _should_skip_docstring(name: str) -> bool:
    """Skip private methods (but not dunders) for docstring generation."""
    return name.startswith("_") and not (name.startswith("__") and name.endswith("__"))


def _doc_for_name(name: str) -> str:
    """Genera una docstring simple a partir del nombre de la funcion o clase."""
    if name in SIMPLE_DOCSTRINGS:
        return SIMPLE_DOCSTRINGS[name]
    readable = name.replace("_", " ").strip()
    return f"{readable[0].upper()}{readable[1:]}."


def _docstring_insertion(
    lines: list[str], lineno: int | None, doc: str
) -> tuple[int, str] | None:
    """Calcula indice y linea de insercion de docstring, o None si ya existe."""
    if lineno is None or lineno < 1 or lineno > len(lines):
        return None
    idx = lineno - 1
    line = lines[idx]
    indent_match = re.match(r'^(\s*)', line)
    indent = indent_match.group(1) if indent_match else ""
    body_indent = indent + "    "
    insertion_idx = idx + 1
    if insertion_idx < len(lines) and lines[insertion_idx].strip() in ("", "#"):
        insertion_idx += 1
    nearby = "\n".join(lines[max(0, idx):min(len(lines), idx + 5)])
    if f'"""{doc[:10]}' in nearby:
        return None
    return insertion_idx, f'{body_indent}"""{doc}"""'


def _function_docstring_fix(
    node: ast.FunctionDef | ast.AsyncFunctionDef, lines: list[str]
) -> tuple[int, str] | None:
    """Calcula la docstring faltante para una funcion, o None si no aplica."""
    if ast.get_docstring(node) or _should_skip_docstring(node.name):
        return None
    return _docstring_insertion(lines, node.lineno, _doc_for_name(node.name))


def _class_docstring_fix(
    node: ast.ClassDef, lines: list[str]
) -> tuple[int, str] | None:
    """Calcula la docstring faltante para una clase publica, o None si no aplica."""
    if ast.get_docstring(node) or node.name.startswith("_"):
        return None
    return _docstring_insertion(lines, node.lineno, _doc_for_name(node.name))


def _fix_missing_docstrings(content: str, filepath: str) -> tuple[str, int]:
    """Add simple docstrings to functions/classes that lack them."""
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return content, 0
    lines = content.split("\n")
    fix_positions: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fix = _function_docstring_fix(node, lines)
        elif isinstance(node, ast.ClassDef):
            fix = _class_docstring_fix(node, lines)
        else:
            continue
        if fix is not None:
            fix_positions.append(fix)
    for idx, doc_line in sorted(fix_positions, key=lambda x: -x[0]):
        lines.insert(idx, doc_line)
    return "\n".join(lines), len(fix_positions)
