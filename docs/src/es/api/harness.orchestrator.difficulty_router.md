<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.difficulty_router`

Difficulty Router — clasifica la complejidad de una tarea y enruta

## `ComplexityFeatures`

Features extraídas de una tarea para clasificación.

### `score() -> float`

Puntaje de complejidad (0.0 = trivial, 1.0 = muy complejo).

### `to\_dict() -> dict[str, Any]`

_Sin docstring._

## `DifficultyRouter`

Router de dificultad que clasifica una tarea y determina el pipeline.

### `route(message: str) -> RoutingDecision`

Clasifica una tarea y devuelve la decisión de ruteo.

**Parámetros:**

- `message`: La tarea del usuario.

**Retorna:** RoutingDecision con nivel de complejidad, pipeline, y features.

### `estimate\_subtasks(message: str) -> int`

Estima cuántas subtasks generará esta tarea.

### `decide\_scale(message: str, decider: ScaleDecider \| None = None) -> int`

Numero de agentes (fan-out) para ``message``, respetando el cap.

**Parámetros:**

- `message`: Tarea del usuario.
- `decider`: Decisor inyectable; si es ``None`` usa ``ScaleDecider()``
(lee el cap del env o ``MAX\_FANOUT\_DEFAULT``).

**Retorna:** Entero ``>= 1`` y ``<= max\_fanout`` (nunca mayor que el cap).

### `route\_slm(message: str, task\_type: str = 'classification') -> dict[str, Any]`

Recomienda la ruta de ejecución SLM-first (ADR-0034).

**Parámetros:**

- `message`: La tarea del usuario.
- `task\_type`: tipo de tarea para SlmRouter (ver SLM\_FRIENDLY\_TASKS).

**Retorna:** Dict con decision (slm/frontier), pipeline, y score.

### `classify\_batch(messages: list[str]) -> dict[str, RoutingDecision]`

Clasifica un batch de mensajes.

## `RoutingDecision`

Decisión completa de ruteo para una tarea.

### `to\_dict() -> dict[str, Any]`

_Sin docstring._
