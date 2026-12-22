"""Helpers de compresion de cuerpo para ``skill_minifier``.

Extraidos para mantener ``skill_minifier.py`` por debajo del limite de
500 lineas (regla AGR) sin cambiar la API publica de ``SkillMinifier``.
"""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass
class _BodyState:
    """Estado mutable del recorrido de lineas del cuerpo."""

    compressed_lines: list[str]
    in_code_block: bool = False
    skip_section: bool = False
    table_lines: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class BodyOptions:
    """Opciones y constantes para comprimir el cuerpo de un skill."""

    preserve_code_blocks: bool
    preserve_checklists: bool
    removable_sections: tuple[str, ...]
    decorative_lines: tuple[str, ...]
    compress_table: Callable[[list[str]], list[str]]


def compress_body(body: str, options: BodyOptions) -> str:
    """Comprime el cuerpo markdown de un skill manteniendo su semantica."""
    if not body:
        return ""
    state = _BodyState(compressed_lines=[])
    for line in body.split("\n"):
        _process_body_line(line, state, options)
    _flush_table(state, options.compress_table)
    cleaned = [line.rstrip() for line in state.compressed_lines]
    return "\n".join(_collapse_empty_lines(cleaned))


def _process_body_line(line: str, state: _BodyState, options: BodyOptions) -> None:
    """Procesa una linea del cuerpo segun estado y opciones."""
    stripped = line.strip()
    if stripped.startswith("```"):
        state.in_code_block = not state.in_code_block
        if options.preserve_code_blocks or state.in_code_block:
            state.compressed_lines.append(line)
        return
    if state.in_code_block:
        state.compressed_lines.append(line)
        return
    if stripped.startswith(("## ", "### ")):
        state.skip_section = _is_removable_heading(stripped, options.removable_sections)
        if not state.skip_section:
            state.compressed_lines.append(line)
        return
    if state.skip_section:
        return
    if _handle_table_line(line, stripped, state, options.compress_table):
        return
    _append_filtered_line(line, stripped, state, options)


def _handle_table_line(
    line: str, stripped: str, state: _BodyState,
    compress_table: Callable[[list[str]], list[str]],
) -> bool:
    """Acumula lineas de tabla y vuelca la tabla pendiente si termina."""
    if stripped.startswith("|"):
        state.table_lines.append(line)
        return True
    if state.table_lines:
        state.compressed_lines.extend(compress_table(state.table_lines))
        state.table_lines = []
    return False


def _flush_table(
    state: _BodyState, compress_table: Callable[[list[str]], list[str]],
) -> None:
    """Vuelca al resultado la ultima tabla pendiente, si existe."""
    if state.table_lines:
        state.compressed_lines.extend(compress_table(state.table_lines))
        state.table_lines = []


def _append_filtered_line(
    line: str, stripped: str, state: _BodyState, options: BodyOptions,
) -> None:
    """Aplica filtros decorativos/emoji/checklist y anade la linea."""
    if any(re.match(pat, stripped) for pat in options.decorative_lines):
        return
    if stripped and all(ord(c) > 127 or c.isspace() for c in stripped):
        return
    if options.preserve_checklists and ("[ ]" in stripped or "[x]" in stripped):
        truncated = stripped[:117] + "..." if len(stripped) > 120 else line
        state.compressed_lines.append(truncated)
        return
    state.compressed_lines.append(line)


def _is_removable_heading(
    stripped: str, removable_sections: tuple[str, ...],
) -> bool:
    """Indica si un encabezado markdown pertenece a una seccion removible."""
    section_name = stripped.lstrip("#").strip().lower()
    return any(removable in section_name for removable in removable_sections)


def _collapse_empty_lines(lines: list[str]) -> list[str]:
    """Elimina lineas vacias consecutivas conservando como maximo una."""
    result: list[str] = []
    prev_empty = False
    for line in lines:
        is_empty = line.strip() == ""
        if is_empty and prev_empty:
            continue
        result.append(line)
        prev_empty = is_empty
    return result
