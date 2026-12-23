"""auto_fix_all prints — reemplazo de print() por logging.

Extraccion mecanica del modulo original
``harness/scripts/auto_fix_all.py`` (sin cambios de logica ni firmas).
"""
from __future__ import annotations

import logging
import re

logger = logging.getLogger("harness.scripts.auto_fix_all")


# =============================================================================
# 1. print() -> logging replacement
# =============================================================================

def _replace_print_line(line: str) -> tuple[str, int]:
    """Transforma una linea print() a logger.info(); devuelve linea y conteo."""
    stripped = line.strip()
    if stripped.startswith(("import ", "from ")):
        return line, 0
    if stripped.startswith(("#", '"""', "'''")):
        return line, 0
    if re.match(r'^_?(safe_print|ok|warn|err|bold|cyan)\s*\(', stripped):
        return line, 0
    if re.match(r'^def\s+_?print\w*\s*\(', stripped):
        return line, 0
    match = re.match(r'^(\s*)print\s*\((.*)\)\s*$', line)
    if match:
        indent = match.group(1)
        args = match.group(2)
        if args.count('"') % 2 != 0 or args.count("'") % 2 != 0:
            return line, 0
        return f'{indent}logger.info({args})', 1
    multi_match = re.match(r'^(\s*)print\s*\($', line)
    if multi_match:
        return f'{multi_match.group(1)}logger.info(', 1
    return line, 0


def _replace_print_with_logging(content: str, filepath: str) -> tuple[str, int]:
    """Replace top-level print() calls with logger.info()."""
    lines = content.split("\n")
    replacements = 0
    new_lines: list[str] = []
    for line in lines:
        new_line, count = _replace_print_line(line)
        new_lines.append(new_line)
        replacements += count
    return "\n".join(new_lines), replacements


def _import_insertion_point(lines: list[str]) -> int:
    """Localiza el indice de insercion tras el ultimo import del bloque inicial."""
    import_end = 0
    for i, line in enumerate(lines):
        if re.match(r'^(import |from )', line) or line.strip() == "":
            if re.match(r'^(import |from )', line):
                import_end = i + 1
        else:
            if import_end > 0:
                break
    return import_end


def _ensure_logger_setup(content: str, filepath: str) -> str:
    """Ensure 'import logging' and logger setup are present."""
    lines = content.split("\n")
    has_import = any(
        re.match(r'^import logging\s*($|#)', line) or
        re.match(r'^from logging import', line)
        for line in lines
    )
    has_logger = any(
        re.match(r'^logger\s*=\s*logging\.getLogger', line)
        for line in lines
    )
    if has_import and has_logger:
        return content
    import_end = _import_insertion_point(lines)
    if not has_import:
        lines.insert(import_end, "import logging")
        import_end += 1
    if not has_logger:
        lines.insert(import_end, "logger = logging.getLogger(__name__)")
    return "\n".join(lines)
