<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.observability.session_replay`

SessionReplay — Reconstruccion del historial de una sesion desde el log.

### `dedupe\_keep\_last(events: list[dict[str, Any]]) -> list[dict[str, Any]]`

Elimina reintentos duplicados conservando la ultima llamada por prompt.

**Parámetros:**

- `events`: Eventos normalizados producidos por SessionReplay.replay().

**Retorna:** Nueva lista sin duplicados (no muta la entrada).

## `SessionNotFoundError(Exception)`

Error por session\_id invalido (vacio/None).

## `SessionReplay`

Reconstruye el historial de una sesion desde un log JSON por linea.

### `replay(session\_id: str, log\_source: Path \| None = None) -> list[dict[str, Any]]`

Reconstruye los eventos de una sesion ordenados por timestamp.

**Parámetros:**

- `session\_id`: ID de la sesion a reconstruir.
- `log\_source`: Ruta alternativa al log (sobreescribe la del init).

**Retorna:** Lista de eventos normalizados (timestamp, role, content,

**Retorna:** session\_id, correlation\_id, level) ordenados cronologicamente.

**Lanza:**

- `SessionNotFoundError`: si session\_id es vacio o None.

### `export\_markdown(session\_id: str, log\_source: Path \| None = None) -> str`

Renderiza la sesion a Markdown legible (USER/ASSISTANT/TOOL).

**Parámetros:**

- `session\_id`: ID de la sesion a exportar.
- `log\_source`: Ruta alternativa al log (sobreescribe la del init).

**Retorna:** String Markdown con eventos agrupados por rol, listo para

**Retorna:** usarse como contexto de modelo.

**Lanza:**

- `SessionNotFoundError`: si session\_id es vacio o None.

### `export\_json(session\_id: str, log\_source: Path \| None = None) -> str`

Exporta la sesion como JSON (lista de eventos normalizados).

**Parámetros:**

- `session\_id`: ID de la sesion a exportar.
- `log\_source`: Ruta alternativa al log (sobreescribe la del init).

**Retorna:** String JSON con la lista de eventos de la sesion.

**Lanza:**

- `SessionNotFoundError`: si session\_id es vacio o None.
