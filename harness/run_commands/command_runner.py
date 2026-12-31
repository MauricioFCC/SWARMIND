"""Ejecucion de comandos con eventos start/end/error en el bus."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any


def run_with_events(
    cmd: str,
    harness_root: Path | None,
    kwargs: dict[str, Any],
    bus: Any,
    trace_id: str,
    *,
    resolve_fn: Callable[[str, Path | None, dict[str, Any]], Any],
    emit_fn: Callable[..., None],
) -> Any:
    """Ejecuta el comando emitiendo eventos de inicio/fin/error al bus."""
    emit_fn(bus, "command.start", cmd, trace_id)
    try:
        result = resolve_fn(cmd, harness_root, kwargs)
    except Exception as exc:
        emit_fn(
            bus, "command.error", cmd, trace_id,
            error=f"{type(exc).__name__}: {exc}",
        )
        raise
    emit_fn(bus, "command.end", cmd, trace_id)
    return result
