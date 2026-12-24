<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.token_optimizer`

Token Optimizer — Optimizacion de tokens y velocidad para sistemas multi-agente.

## `OutputFormat(str, Enum)`

Formatos de salida estructurada.

### `structured\_prompt(instruction: str, schema: dict[str, Any] \| None = None, format: OutputFormat = OutputFormat.JSON\_SCHEMA, max\_tokens: int = 500) -> str`

Generar prompt con formato de salida estructurada.

## `PipelineTask`

Tarea en un pipeline DAG.

## `PipelineSchedule`

Schedule de ejecucion paralela.

### `build\_dag(tasks: list[PipelineTask]) -> PipelineSchedule`

Construir schedule de ejecucion paralela desde un DAG de tareas.

### `estimate\_speedup(schedule: PipelineSchedule) -> float`

Estimar speedup del schedule paralelo vs secuencial.

## `AgentBudget`

Presupuesto de tokens por agente.

## `TokenBudgetManager`

Gestion de presupuesto de tokens por agente.

### `register\_agent(agent: str, weight: float = 1.0, priority: int = 5) -> AgentBudget`

Registrar agente con presupuesto proporcional a su peso.

### `spend(agent: str, tokens: int) -> bool`

Gastar tokens de un agente.

### `get\_stats() -> dict[str, Any]`

Obtener estadisticas de uso.
