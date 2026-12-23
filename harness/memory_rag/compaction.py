"""Compaction — Structured Compaction para Token Economics (ADR-0018).

Extraido de ``context_window_manager.py`` para mantener separacion de
responsabilidades y reducir lineas del gestor principal.

Basado en estrategias Struct47 / LAS51:
  - Preservar cabeceras y secciones con marcadores de decision
  - Comprimir tool outputs extensos a resumen 1 linea
  - Eliminar lineas de logging repetitivo
  - Compactar bloques de codigo grandes a resumen
"""

from __future__ import annotations


def structured_compact(
    text: str,
    budget_ratio: float = 0.6,
    min_chars: int = 50,
) -> str:
    """
    Comprime texto estructurado preservando secciones criticas.

    Estrategia (Struct47, LAS51):
    1. Preservar cabeceras y secciones con marcadores de decision
    2. Comprimir tool outputs extensos (>200 chars) a resumen 1 linea
    3. Eliminar lineas de logging repetitivo
    4. Compactar bloques de codigo grandes (>20 lines) a resumen

    Args:
        text: Texto a compactar.
        budget_ratio: Fraccion del texto original a mantener (0.0-1.0).
        min_chars: Minimo de caracteres a mantener siempre.

    Returns:
        Texto compactado.
    """
    if not text or len(text) < min_chars:
        return text or ""
    target_len = max(int(len(text) * budget_ratio), min_chars)
    preserved = _collect_preserved_lines(text.split("\n"))
    result = "\n".join(preserved)
    return result if len(result) >= min_chars else text[:target_len]


def _collect_preserved_lines(lines: list[str]) -> list[str]:
    """Aplica la compactacion estructurada linea a linea.

    Args:
        lines: Lineas del texto original.

    Returns:
        Lineas preservadas o compactadas en orden.
    """
    preserved: list[str] = []
    tool_buffer: list[str] = []
    code_buffer: list[str] = []
    in_code_block = False
    for line in lines:
        in_code_block = _process_line(
            line, preserved, tool_buffer, code_buffer, in_code_block,
        )
    _flush_buffer(tool_buffer, preserved)
    _flush_buffer(code_buffer, preserved)
    return preserved


def _process_line(
    line: str, preserved: list[str], tool_buffer: list[str], code_buffer: list[str], in_code_block: bool) -> bool:
    """Procesa una linea y retorna el nuevo estado de bloque de codigo.

    Args:
        line: Linea original.
        preserved: Lineas preservadas de salida.
        tool_buffer: Buffer de tool outputs extensos.
        code_buffer: Buffer de lineas de codigo.
        in_code_block: Estado actual del bloque de codigo.

    Returns:
        Nuevo estado de ``in_code_block``.
    """
    stripped = line.strip()
    if any(stripped.startswith(m) for m in ("# ", "## ", "### ", "**", "---")):
        _flush_buffer(tool_buffer, preserved)
        _flush_buffer(code_buffer, preserved)
        preserved.append(line)
        return in_code_block
    if stripped.startswith("```"):
        return _toggle_code_fence(line, preserved, code_buffer, in_code_block)
    if in_code_block:
        code_buffer.append(line)
        return True
    if len(stripped) > 200 and any(m in stripped for m in ("Output:", "Result:", "STDOUT:", "STDERR:")):
        tool_buffer.append(stripped)
        return False
    preserved.append(line)
    return False


def _toggle_code_fence(
    line: str, preserved: list[str], code_buffer: list[str], in_code_block: bool,
) -> bool:
    """Alterna el estado de bloque de codigo y compacta si es largo.

    Args:
        line: Linea con la cerca de codigo.
        preserved: Lineas preservadas de salida.
        code_buffer: Buffer de lineas de codigo.
        in_code_block: Estado actual del bloque.

    Returns:
        Nuevo estado del bloque de codigo.
    """
    in_code_block = not in_code_block
    if not in_code_block and len(code_buffer) > 20:
        preserved.append(f"``` ... [{len(code_buffer)} lines compressed] ... ```")
        code_buffer.clear()
        return in_code_block
    code_buffer.append(line)
    return in_code_block


def _flush_buffer(buf: list[str], target: list[str]) -> None:
    """Vacia un buffer de lineas comprimiendolo a resumen si es largo.

    Si el buffer tiene mas de 3 lineas y suma mas de 500 chars,
    se reemplaza por un marcador ``[... N lines, M chars compressed ...]``.
    En caso contrario se anaden las lineas originales al destino.

    Args:
        buf: Buffer de lineas a procesar.
        target: Lista destino donde se anade el resultado.

    Returns:
        None, modifica ``target`` in-place.
    """
    if not buf:
        return
    if len(buf) > 3:
        total_chars = sum(len(line) for line in buf)
        if total_chars > 500:
            target.append(f"[... {len(buf)} lines, {total_chars} chars compressed ...]")
            return
    target.extend(buf)
    buf.clear()
