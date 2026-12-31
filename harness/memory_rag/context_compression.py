"""
context_compression — Estrategias de compresion de ventana de contexto.

Extraido de context_window_manager.py para mantener modulos < 900 lines.

Incluye:
    - Summarization de conversacion
    - Observation Masking (JetBrains 2026)
    - Compresion agresiva de tool outputs
    - Hard truncation (last resort)
    - Default summary
    - Message summarization
"""

from __future__ import annotations

import logging
import re
from typing import Any

from harness.common import CHARS_PER_TOKEN

logger = logging.getLogger(__name__)

# Resumen de conversacion: chars max
MAX_SUMMARY_CHARS = 500

# Sliding window: mantener ultimos N mensajes completos
SLIDING_WINDOW_SIZE = 6


def summarize_conversation(self: Any, section: Any) -> bool:
    """Summarize conversation history to fit within budget.

    Args:
        self: Instancia de ContextWindowManager.
        section: ContextSection con el historial de conversacion.

    Returns:
        True si se comprimio algo.
    """
    if not section.content or not _section_over_budget(self, section):
        return False
    # Split into messages
    messages = section.content.split("\n\n")
    if len(messages) <= 3:
        section.truncate_to_budget()
        return True
    # Keep last N messages, summarize rest
    keep_count = min(SLIDING_WINDOW_SIZE, len(messages) - 1)
    keep = messages[-keep_count:]
    summarize_chunk = messages[:-keep_count]
    section.content = _compacted_conversation(summarize_chunk, keep)
    section.compressed = True
    if self._count_tokens(section.content) > section.max_tokens:
        section.truncate_to_budget()
    return True


def _compacted_conversation(summarize_chunk: list[str], keep: list[str]) -> str:
    """Construye el contenido compactado con resumen y ventana deslizante.

    Args:
        summarize_chunk: Mensajes antiguos a resumir.
        keep: Mensajes recientes que se conservan completos.

    Returns:
        Texto compactado listo para ``section.content``.
    """
    summary = _default_summary_fn("\n".join(summarize_chunk))
    return (
        f"[COMPACTED - {len(summarize_chunk)} previous messages]\n"
        f"{summary}\n\n"
        + "\n\n".join(keep)
    )


def compress_tool_outputs(self: Any, section: Any) -> bool:
    """Comprime tool outputs con Observation Masking primero, luego truncado legacy.

    Observation Masking (JetBrains 2026): reemplaza contenido extenso
    de herramientas con placeholders [tool_output:{name}:{id}], preservando
    metadata (status, duration) y primeras 3 lineas de contenido.

    Args:
        self: Instancia de ContextWindowManager.
        section: ContextSection con tool outputs.

    Returns:
        True si se comprimio algo.
    """
    if not section.content:
        return False
    # Step 1: Observation Masking
    if getattr(self, '_use_observation_masking', False) and _apply_masking_if_changed(self, section):
        return True
    # Step 2: Legacy truncation (fallback)
    if not _section_over_budget(self, section):
        return section.compressed
    section.content = _legacy_truncate_tool_outputs(section.content)
    section.compressed = True
    return True


def _apply_masking_if_changed(self: Any, section: Any) -> bool:
    """Aplica Observation Masking y reporta si la seccion quedo en presupuesto.

    Args:
        self: Instancia de ContextWindowManager.
        section: ContextSection con tool outputs.

    Returns:
        True si el masking cambio el contenido y ya cabe en el presupuesto.
    """
    masked = _apply_observation_masking(section.content)
    if masked == section.content:
        return False
    section.content = masked
    section.compressed = True
    if not _section_over_budget(self, section):
        logger.debug(
            "Observation masking applied to '%s', within budget",
            section.name,
        )
        return True
    return False


def _legacy_truncate_tool_outputs(text: str) -> str:
    """Trunca resultados de herramientas conservando 3 lineas por bloque.

    Args:
        text: Contenido de la seccion con tool outputs.

    Returns:
        Texto con cada bloque de tool result truncado a 3 lineas.
    """
    compressed: list[str] = []
    in_tool_result = False
    tool_result_lines = 0
    for line in text.split("\n"):
        if line.startswith(("Tool:", ">")):
            in_tool_result = True
            tool_result_lines = 0
            compressed.append(line)
            continue
        if in_tool_result:
            tool_result_lines += 1
            if tool_result_lines <= 3:
                compressed.append(line)
            elif tool_result_lines == 4:
                compressed.append("  ... (result truncated)")
            continue
        compressed.append(line)
    return "\n".join(compressed)


def hard_truncate(self: Any, window: Any) -> Any:
    """Last resort: hard truncate at token limit.

    Removes content from lowest priority sections first.

    Args:
        self: Instancia de ContextWindowManager.
        window: ContextWindow a truncar.

    Returns:
        ContextWindow truncado.
    """
    from harness.memory_rag.context_window_manager import PRIORITY_LOW
    max_tokens_limit = int(window.total_budget * 0.95)
    section_tokens = _window_section_tokens(self, window)
    ordered = sorted(
        window.sections.items(),
        key=lambda x: (x[1].priority, section_tokens.get(x[0], 0)),
        reverse=True,
    )
    current_tokens = sum(section_tokens.values())
    current_tokens = _truncate_window_sections(
        self, window, ordered, section_tokens, current_tokens, max_tokens_limit, PRIORITY_LOW,
    )
    return window


def _window_section_tokens(self: Any, window: Any) -> dict[str, int]:
    """Cuenta tokens por seccion de la ventana actual.

    Args:
        self: Instancia de ContextWindowManager.
        window: ContextWindow a inspeccionar.

    Returns:
        Dict {nombre_seccion: tokens}.
    """
    return {
        name: self._count_tokens(s.content)
        for name, s in window.sections.items()
    }


def _truncate_window_sections(
    self: Any, window: Any, ordered: list[tuple[str, Any]], section_tokens: dict[str, int],
    current_tokens: int, max_tokens_limit: int, priority_low: int,
) -> int:
    """Recorre las secciones ordenadas y trunca hasta cumplir el limite.

    Args:
        self: Instancia de ContextWindowManager.
        window: ContextWindow a truncar.
        ordered: Secciones ordenadas por prioridad y tokens.
        section_tokens: Tokens por nombre de seccion.
        current_tokens: Tokens totales actuales.
        max_tokens_limit: Limite de tokens permitido.
        priority_low: Umbral de prioridad baja.

    Returns:
        Tokens totales actualizados.
    """
    for name, section in ordered:
        if current_tokens <= max_tokens_limit:
            break
        if section.frozen:
            continue
        current_tokens = _truncate_section_if_needed(
            self, window, name, section, section_tokens.get(name, 0),
            current_tokens, priority_low,
        )
    return current_tokens


def _truncate_section_if_needed(
    self: Any, window: Any, name: str, section: Any,
    section_token_count: int, current_tokens: int, priority_low: int,
) -> int:
    """Elimina o recorta una seccion segun su prioridad y tamano.

    Args:
        self: Instancia de ContextWindowManager.
        window: ContextWindow a truncar.
        name: Nombre de la seccion.
        section: Seccion a evaluar.
        section_token_count: Tokens actuales de la seccion.
        current_tokens: Tokens totales acumulados.
        priority_low: Umbral de prioridad baja importado por el llamador.

    Returns:
        Tokens totales actualizados.
    """
    if section.priority >= priority_low and section_token_count > 25:
        window.remove_section(name)
        current_tokens -= section_token_count
        logger.debug("Hard truncate: removed section '%s'", name)
        return current_tokens
    if section_token_count > 5:
        _compress_section_content(self, section)
        new_tokens = self._count_tokens(section.content)
        current_tokens = current_tokens - section_token_count + new_tokens
        logger.debug("Hard truncate: compressed section '%s'", name)
    return current_tokens


def _compress_section_content(self: Any, section: Any) -> None:
    """Recorta el contenido de una seccion al 50% de su presupuesto.

    Args:
        self: Instancia de ContextWindowManager.
        section: ContextSection a comprimir in-place.
    """
    keep_tokens = min(50, int(section.max_tokens * 0.5))
    if getattr(self, '_use_real_tokenizer', False) and self._token_estimator is not None:
        section.content = self._token_estimator.truncate_to_token_limit(
            section.content, max(1, keep_tokens)
        ) + "\n[...]"
    else:
        keep_chars = min(200, int(section.max_tokens * CHARS_PER_TOKEN * 0.5))
        section.content = section.content[:keep_chars] + "\n[...]"
    section.compressed = True


def _apply_observation_masking(text: str, max_tokens: int = 500) -> str:
    """Observation Masking: reemplaza outputs grandes de herramientas por placeholders.

    Args:
        text: Texto a procesar.
        max_tokens: Si el texto tiene menos tokens estimados, se devuelve intacto.

    Returns:
        Texto con observation masking aplicado.
    """
    if len(text) <= int(max_tokens * CHARS_PER_TOKEN):
        return text
    tool_starter, inner_starter, meta_pattern = _masking_patterns()
    lines = text.split('\n')
    result: list[str] = []
    i = 0
    block_counter = 0
    while i < len(lines):
        if not tool_starter.match(lines[i].strip()):
            result.append(lines[i])
            i += 1
            continue
        i, block_counter = _append_masked_block(
            lines, i, result, block_counter, inner_starter, meta_pattern,
        )
    return '\n'.join(result)


def _append_masked_block(
    lines: list[str], start: int, result: list[str], block_counter: int,
    inner_starter: re.Pattern[str], meta_pattern: re.Pattern[str],
) -> tuple[int, int]:
    """Agrega a ``result`` un bloque de tool output enmascarado.

    Args:
        lines: Lineas del texto completo.
        start: Indice de la linea de cabecera.
        result: Lista de salida acumulada.
        block_counter: Contador de bloques enmascarados.
        inner_starter: Patron de inicio de otro bloque.
        meta_pattern: Patron de lineas de metadata.

    Returns:
        Tupla (siguiente_indice, contador_actualizado).
    """
    tool_name = _tool_name_from_line(lines[start])
    result.append(lines[start])
    meta_buf, content_buf, i = _collect_tool_block(
        lines, start + 1, inner_starter, meta_pattern,
    )
    result.extend(meta_buf)
    result.extend(content_buf[:3])
    if len(content_buf) > 3:
        result.append(f'[tool_output:{tool_name}:{block_counter}]')
        block_counter += 1
    return i, block_counter


def _masking_patterns() -> tuple[re.Pattern[str], re.Pattern[str], re.Pattern[str]]:
    """Compila los patrones de deteccion de bloques de tool output.

    Returns:
        Tupla (starter, inner_starter, meta_pattern) compilados.
    """
    tool_starter = re.compile(
        r'^\s*(?:Tool[:>\s]|>|Result[:>\s]|Output[:>\s]|Response[:>\s]|Data[:>\s])'
    )
    inner_tool_starter = re.compile(r'^\s*(?:Tool[:>\s]|>)')
    meta_pattern = re.compile(r'^\s*(Status|Duration|Time|Error|Exit)[:\s]')
    return tool_starter, inner_tool_starter, meta_pattern


def _tool_name_from_line(line: str) -> str:
    """Detecta el nombre del tool desde la linea de cabecera.

    Args:
        line: Linea de cabecera del bloque.

    Returns:
        Prefijo detectado o ``tool`` por defecto.
    """
    stripped = line.strip().lower()
    for prefix in ('tool', 'result', 'output', 'response', 'data'):
        if stripped.startswith(prefix):
            return prefix
    return 'tool'


def _collect_tool_block(
    lines: list[str],
    start: int,
    inner_starter: re.Pattern[str],
    meta_pattern: re.Pattern[str],
) -> tuple[list[str], list[str], int]:
    """Recolecta metadata y contenido de un bloque de tool output.

    Args:
        lines: Lineas del texto completo.
        start: Indice de la primera linea tras la cabecera.
        inner_starter: Patron de inicio de otro bloque.
        meta_pattern: Patron de lineas de metadata.

    Returns:
        Tupla (meta_buf, content_buf, siguiente_indice).
    """
    meta_buf: list[str] = []
    content_buf: list[str] = []
    i = start
    while i < len(lines):
        if inner_starter.match(lines[i].strip()):
            break
        if meta_pattern.match(lines[i].strip()):
            meta_buf.append(lines[i])
        elif lines[i].strip():
            content_buf.append(lines[i])
        i += 1
    return meta_buf, content_buf, i


def aggressive_compress(text: str) -> str:
    """Compress text aggressively by removing redundant whitespace/lines.

    Args:
        text: Texto a comprimir.

    Returns:
        Texto comprimido (max 1000 chars).
    """
    lines = [line for line in text.split("\n") if line.strip()]
    text_compressed = "\n".join(lines)
    text_compressed = re.sub(r" {2,}", " ", text_compressed)
    return text_compressed[:1000]


def _default_summary_fn(text: str) -> str:
    """Default summarization: extract first meaningful lines.

    Args:
        text: Texto a resumir.

    Returns:
        Resumen de maximo MAX_SUMMARY_CHARS caracteres.
    """
    text = text.strip()
    if len(text) <= MAX_SUMMARY_CHARS:
        return text
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    summary_lines: list[str] = []
    char_count = 0
    for line in lines:
        char_count += len(line) + 1
        if char_count > MAX_SUMMARY_CHARS:
            break
        summary_lines.append(line)
    return " | ".join(summary_lines) if summary_lines else text[:MAX_SUMMARY_CHARS]


def summarize_messages(messages: list[dict[str, Any]]) -> str:
    """Summarize a list of messages.

    Args:
        messages: Lista de mensajes con 'role' y 'content'.

    Returns:
        Resumen textual de los mensajes.
    """
    key_points: list[str] = []
    for msg in messages:
        role = msg.get("role", "?")
        content = msg.get("content", "")
        if isinstance(content, str) and content:
            if len(content) > 150:
                content = content[:150] + "..."
            key_points.append(f"[{role}] {content}")
    return " | ".join(key_points) if key_points else "(history compressed)"


def _section_over_budget(self: Any, section: Any) -> bool:
    """Verifica si una seccion excede su presupuesto de tokens.

    Args:
        self: Instancia de ContextWindowManager.
        section: ContextSection a verificar.

    Returns:
        True si supera su max_tokens.
    """
    return self._count_tokens(section.content) > section.max_tokens
