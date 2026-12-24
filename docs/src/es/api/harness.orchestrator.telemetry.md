<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.telemetry`

Telemetría estructurada para sistemas multi-agente.

## `SubtaskRecord`

Registro de una subtask ejecutada.

### `to\_dict() -> dict`

_Sin docstring._

## `LevelRecord`

Registro de un nivel de ejecución.

### `to\_dict() -> dict`

_Sin docstring._

## `SessionTelemetry`

Telemetría completa de una sesión.

### `add\_level(level: LevelRecord) -> None`

_Sin docstring._

### `record\_subtask(level\_idx: int, record: SubtaskRecord) -> None`

Añade un subtask record y actualiza estadísticas.

### `get\_subtask\_history() -> list[dict]`

Flat list of all subtask entries, compatible with CognitiveState format.

**Retorna:** List of dicts with keys: subtask\_id, agent, description, timestamp.

### `record\_error() -> None`

Incrementa el contador de errores (delegado desde CognitiveState).

### `record\_warning() -> None`

Incrementa el contador de warnings (delegado desde CognitiveState).

### `get\_error\_count() -> int`

Retorna el total de errores.

### `get\_warning\_count() -> int`

Retorna el total de warnings.

### `finalize(status: str = 'completed') -> None`

_Sin docstring._

### `summary() -> dict`

Resumen ejecutivo de la sesión.

### `to\_dict() -> dict`

_Sin docstring._

## `TelemetryTracker`

Tracker de telemetría.

### `enable\_golden\_signals(\*\*kwargs) -> GoldenSignals`

Habilita Golden Signals LLM en este tracker (Composition Root).

**Parámetros:**

- `\*\*kwargs`: argumentos para GoldenSignals (cost\_input\_per\_1k,
cost\_output\_per\_1k, cache\_read\_discount).

**Retorna:** La instancia de GoldenSignals creada.

### `start\_session(session\_id: str, task: str, project: str = '') -> SessionTelemetry`

Inicia una sesión de telemetría.

### `get\_session(session\_id: str) -> SessionTelemetry \| None`

_Sin docstring._

### `list\_sessions() -> list[str]`

_Sin docstring._

### `finalize\_session(session\_id: str, status: str = 'completed') -> None`

Finaliza una sesión y la exporta.

### `export(session\_id: str) -> str \| None`

Exporta la telemetría de una sesión a JSON.

### `export\_all() -> list[str]`

Exporta todas las sesiones.

### `export\_summary() -> str`

Exporta un resumen de todas las sesiones.

### `load\_all() -> dict[str, SessionTelemetry]`

Carga todas las sesiones desde archivos JSON.

### `clear() -> None`

Limpia todas las sesiones en memoria (sin borrar archivos).

### `track\_subtask(telemetry\_tracker: TelemetryTracker)`

Decorator que trackea automáticamente una ejecución de subtask.
