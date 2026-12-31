"""Compresor determinista de salida shell para ahorrar tokens (ciclo 11.125).

WHAT: normaliza ANSI/CRLF, minifica JSON, deduplica lineas, recorta lineas
largas y aplica presupuesto de lineas/chars con marca explicita.
WHY: las salidas de comandos dev consumen contexto; se toma el diseno de RTK
(nunca peor, exit passthrough) sin binarios externos.
WHERE: `scripts/swarmind.py run` y `.opencode/commands/run.md`.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass

logger = logging.getLogger("harness.quality.shell_compress")

DEFAULT_MAX_LINES = 120
DEFAULT_MAX_CHARS = 12000
DEFAULT_MAX_LINE_CHARS = 240
_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
_ANSI_SIMPLE_RE = re.compile(r"\x1b[@-_]")


@dataclass(frozen=True)
class CompressedOutput:
    """Resultado de comprimir una salida de comando.

    Attributes:
        text: Texto comprimido (o el original si no se pudo reducir).
        raw_chars: Tamano original en caracteres.
        out_chars: Tamano final en caracteres.
        raw_lines: Lineas originales.
        out_lines: Lineas finales.
        saved_pct: Porcentaje de ahorro (0..100).
        estimated_tokens_before: Estimacion chars // 4 original.
        estimated_tokens_after: Estimacion chars // 4 final.
        truncated: True si se aplico marca de truncado.
        kind: ``raw`` | ``compressed`` | ``json`` | ``empty``.
    """

    text: str
    raw_chars: int
    out_chars: int
    raw_lines: int
    out_lines: int
    saved_pct: float
    estimated_tokens_before: int
    estimated_tokens_after: int
    truncated: bool
    kind: str


def compress_output(
    text: str, *, max_lines: int = DEFAULT_MAX_LINES,
    max_chars: int = DEFAULT_MAX_CHARS,
    max_line_chars: int = DEFAULT_MAX_LINE_CHARS,
) -> CompressedOutput:
    """Comprime salida shell respetando presupuesto (nunca peor)."""
    raw_chars, raw_lines = len(text), len(text.splitlines())
    if not text:
        return CompressedOutput("", 0, 0, 0, 0, 0.0, 0, 0, False, "empty")
    candidate, kind = _candidate(text, max_line_chars)
    lines, truncated_lines = _truncate_lines(candidate.split("\n"), max_lines)
    candidate, truncated_chars = _truncate_chars("\n".join(lines), max_chars)
    truncated = truncated_lines or truncated_chars
    if len(candidate) >= raw_chars:
        return _raw_result(text, raw_chars, raw_lines)
    out_chars = len(candidate)
    saved = round((1.0 - out_chars / raw_chars) * 100.0, 1)
    return CompressedOutput(
        text=candidate,
        raw_chars=raw_chars,
        out_chars=out_chars,
        raw_lines=raw_lines,
        out_lines=len(candidate.splitlines()),
        saved_pct=saved,
        estimated_tokens_before=raw_chars // 4,
        estimated_tokens_after=out_chars // 4,
        truncated=truncated,
        kind=kind,
    )


def _raw_result(text: str, raw_chars: int, raw_lines: int) -> CompressedOutput:
    """Devuelve el resultado sin cambios (fallback nunca peor)."""
    tokens = raw_chars // 4
    return CompressedOutput(
        text=text,
        raw_chars=raw_chars,
        out_chars=raw_chars,
        raw_lines=raw_lines,
        out_lines=len(text.splitlines()),
        saved_pct=0.0,
        estimated_tokens_before=tokens,
        estimated_tokens_after=tokens,
        truncated=False,
        kind="raw",
    )


def _candidate(text: str, max_line_chars: int) -> tuple[str, str]:
    """Genera el candidato comprimido (JSON minificado o lineas compactadas)."""
    stripped = _strip_ansi(text)
    json_text = _minify_json(stripped)
    if json_text is not None:
        return json_text, "json"
    lines = _compact_lines(stripped.splitlines(), max_line_chars)
    return "\n".join(lines), "compressed"


def _strip_ansi(text: str) -> str:
    """Elimina secuencias ANSI y normaliza CRLF/CR a LF."""
    clean = _ANSI_RE.sub("", text)
    clean = _ANSI_SIMPLE_RE.sub("", clean)
    return clean.replace("\r\n", "\n").replace("\r", "\n")


def _minify_json(text: str) -> str | None:
    """Minifica JSON valido si queda mas corto que el texto recortado."""
    trimmed = text.strip()
    if not trimmed or trimmed[0] not in "{[":
        return None
    try:
        obj = json.loads(trimmed)
    except (ValueError, TypeError) as exc:
        logger.debug("shell_compress: JSON no parseable (%s)", exc)
        return None
    packed = json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return packed if len(packed) < len(trimmed) else None


def _compact_lines(lines: list[str], max_line_chars: int) -> list[str]:
    """Deduplica, colapsa blancos y recorta lineas largas conservando orden."""
    result: list[str] = []
    seen: set[str] = set()
    for raw in lines:
        line = raw.rstrip()
        if not line:
            continue
        clipped = line[:max_line_chars] + "..." if len(line) > max_line_chars else line
        if clipped in seen:
            continue
        seen.add(clipped)
        result.append(clipped)
    return result


def _trim_blank_edges(lines: list[str]) -> list[str]:
    """Quita lineas vacias al inicio y al final."""
    start = 0
    end = len(lines)
    while start < end and lines[start] == "":
        start += 1
    while end > start and lines[end - 1] == "":
        end -= 1
    return lines[start:end]


def _truncate_lines(lines: list[str], max_lines: int) -> tuple[list[str], bool]:
    """Conserva head/tail con marca explicita si supera ``max_lines``."""
    limit = max(2, max_lines)
    if len(lines) <= limit:
        return lines, False
    skipped = len(lines) - limit + 1
    head = limit // 2
    tail = limit - head - 1
    marker = f"... [TRUNCADO: {skipped} lineas omitidas] ..."
    kept = [*lines[:head], marker]
    if tail > 0:
        kept.extend(lines[-tail:])
    return kept, True


def _truncate_chars(text: str, max_chars: int) -> tuple[str, bool]:
    """Recorta por presupuesto de chars conservando cabeza/cola y marca."""
    if len(text) <= max_chars:
        return text, False
    marker = f"... [TRUNCADO: {len(text)} caracteres omitidos] ..."
    room = max(0, max_chars - len(marker))
    head = room // 2
    tail = room - head
    prefix = text[:head]
    suffix = text[-tail:] if tail > 0 else ""
    return f"{prefix}{marker}{suffix}", True


__all__ = [
    "DEFAULT_MAX_CHARS",
    "DEFAULT_MAX_LINES",
    "DEFAULT_MAX_LINE_CHARS",
    "CompressedOutput",
    "compress_output",
]
