<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.token_optimizer`

Token Optimizer — Optimizacion de tokens y velocidad para sistemas multi-agente.

## `OutputFormat(str, Enum)`

Formatos de salida estructurada.

### `structured\_prompt(instruction: str, schema: dict[str, Any] \| None = None, format: OutputFormat = OutputFormat.JSON\_SCHEMA, max\_tokens: int = 500) -> str`

Generar prompt con formato de salida estructurada.

**Parámetros:**

- `instruction`: Instruccion para el agente.
- `schema`: Schema JSON para validacion de salida.
- `format`: Formato de salida (JSON\_SCHEMA recomendado).
- `max\_tokens`: Maximo de tokens de respuesta.

**Retorna:** Prompt optimizado para ahorro de tokens.

## `PipelineTask`

Tarea en un pipeline DAG.

## `PipelineSchedule`

Schedule de ejecucion paralela.

### `build\_dag(tasks: list[PipelineTask]) -> PipelineSchedule`

Construir schedule de ejecucion paralela desde un DAG de tareas.

**Parámetros:**

- `tasks`: Lista de tareas con dependencias.

**Retorna:** Schedule con niveles de ejecucion paralela.

### `estimate\_speedup(schedule: PipelineSchedule) -> float`

Estimar speedup del schedule paralelo vs secuencial.

**Parámetros:**

- `schedule`: Schedule del pipeline.

**Retorna:** Factor de speedup estimado.

## `AgentBudget`

Presupuesto de tokens por agente.

## `TokenBudgetManager`

Gestion de presupuesto de tokens por agente.

### `register\_agent(agent: str, weight: float = 1.0, priority: int = 5) -> AgentBudget`

Registrar agente con presupuesto proporcional a su peso.

**Parámetros:**

- `agent`: Nombre del agente.
- `weight`: Peso relativo (1.0 = default).
- `priority`: Prioridad.

**Retorna:** AgentBudget creado.

### `spend(agent: str, tokens: int) -> bool`

Gastar tokens de un agente.

**Parámetros:**

- `agent`: Nombre del agente.
- `tokens`: Tokens a gastar.

**Retorna:** True si hay presupuesto suficiente, False si no.

### `get\_stats() -> dict[str, Any]`

Obtener estadisticas de uso.
