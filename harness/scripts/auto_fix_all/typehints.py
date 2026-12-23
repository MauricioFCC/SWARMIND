"""auto_fix_all typehints — agregado de type hints faltantes.

Extraccion mecanica del modulo original
``harness/scripts/auto_fix_all.py`` (sin cambios de logica ni firmas).
"""
from __future__ import annotations

import ast
import logging
import re

logger = logging.getLogger("harness.scripts.auto_fix_all")


# =============================================================================
# 2. Missing type hints
# =============================================================================

def _should_skip_type_hint(node_name: str) -> bool:
    """Skip dunder methods like __init__, __str__, etc."""
    return node_name.startswith("__") and node_name.endswith("__")


def _has_return_value(node: ast.AST) -> bool:
    """Indica si la funcion contiene algun return con valor."""
    for child in ast.walk(node):
        if isinstance(child, ast.Return) and child.value is not None:
            return True
    return False


def _type_fix_for_node(
    node: ast.FunctionDef | ast.AsyncFunctionDef, lines: list[str]
) -> tuple[int, str, str] | None:
    """Calcula el reemplazo de firma si falta el tipo de retorno."""
    if _should_skip_type_hint(node.name) or node.returns is not None:
        return None
    suffix = " -> Any" if _has_return_value(node) else " -> None"
    lineno = node.lineno
    if lineno is None:
        return None
    idx = lineno - 1
    if idx < 0 or idx >= len(lines):
        return None
    line = lines[idx]
    if not re.match(r'^(\s*async\s+)?def\s+\w+\s*\(', line):
        return None
    if "):" not in line or "->" in line:
        return None
    new_line = line.replace("):", f"){suffix}:", 1)
    if line == new_line:
        return None
    return idx, line, new_line


def _fix_missing_type_hints(content: str, filepath: str) -> tuple[str, int]:
    """Add -> None or -> Any to functions without return type hints."""
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return content, 0
    lines = content.split("\n")
    fixes: list[tuple[int, str, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        fix = _type_fix_for_node(node, lines)
        if fix is not None:
            fixes.append(fix)
    for idx, original, new_line in sorted(fixes, key=lambda x: -x[0]):
        if lines[idx] == original:
            lines[idx] = new_line
    new_content = "\n".join(lines)
    if fixes:
        new_content = _ensure_typing_import(new_content, need_any=True)
    return new_content, len(fixes)


def _ensure_typing_import(content: str, need_any: bool = True) -> str:
    """Ensure 'from typing import Any' is present when needed."""
    if not need_any:
        return content

    # Check if Any is already imported
    for line in content.split("\n"):
        if "Any" in line and ("from typing" in line or "import typing" in line):
            return content

    # Find existing typing import
    lines = content.split("\n")
    for i, line in enumerate(lines):
        m = re.match(r'^from typing import\s+(.*)', line)
        if m:
            existing = m.group(1)
            if "Any" not in existing:
                lines[i] = f"from typing import {existing.strip()}, Any"
            return "\n".join(lines)

    # No typing import exists; add one
    # Find import section end
    import_end = 0
    for i, line in enumerate(lines):
        if re.match(r'^(import |from )', line):
            import_end = i + 1

    lines.insert(import_end, "from typing import Any")
    return "\n".join(lines)
