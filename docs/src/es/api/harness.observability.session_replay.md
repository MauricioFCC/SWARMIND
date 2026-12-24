<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.observability.session_replay`

SessionReplay — Reconstruccion del historial de una sesion desde el log.

### `dedupe\_keep\_last(events: list[dict[str, Any]]) -> list[dict[str, Any]]`

Elimina reintentos duplicados conservando la ultima llamada por prompt.

## `SessionNotFoundError(Exception)`

Error por session\_id invalido (vacio/None).

## `SessionReplay`

Reconstruye el historial de una sesion desde un log JSON por linea.

### `replay(session\_id: str, log\_source: Path \| None = None) -> list[dict[str, Any]]`

Reconstruye los eventos de una sesion ordenados por timestamp.

### `export\_markdown(session\_id: str, log\_source: Path \| None = None) -> str`

Renderiza la sesion a Markdown legible (USER/ASSISTANT/TOOL).

### `export\_json(session\_id: str, log\_source: Path \| None = None) -> str`

Exporta la sesion como JSON (lista de eventos normalizados).
