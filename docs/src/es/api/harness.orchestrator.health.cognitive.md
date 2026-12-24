<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.health.cognitive`

Health cognitive — clase ``CognitiveState`` (tracking de progreso).

## `CognitiveState`

Estado cognitivo de una sesion activa.

### `record\_subtask(subtask\_id: str, agent: str, description: str) -> None`

Registra la ejecucion de una subtask para analisis.

### `record\_progress() -> None`

Registra que hubo progreso (avance a nuevo nivel).

### `record\_error() -> None`

Registra un error (delega a telemetry si esta disponible).

### `record\_warning() -> None`

Registra un warning (delega a telemetry si esta disponible).

### `check\_repeater() -> str \| None`

Detecta si la misma subtask se repite sin cambio.

### `check\_wanderer() -> str \| None`

Detecta si no hay progreso desde hace tiempo.

### `check\_looper() -> str \| None`

Detecta alternancia entre mismas subtasks.

### `check\_timeout() -> str \| None`

Detecta si un nivel lleva demasiado tiempo.

### `get\_health() -> dict`

Evalua todos los checkers cognitivos.
