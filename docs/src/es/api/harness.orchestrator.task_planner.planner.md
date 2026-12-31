<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.task_planner.planner`

Clase ``TaskPlanner`` — descomposición de mensajes en planes DAG.

## `TaskPlanner`

Decomposes user messages into structured execution plans (DAG).

### `decompose(message: str) -> TaskPlan`

Decompose a user message into a structured TaskPlan.

**Parámetros:**

- `message`: The user's request/message.

**Retorna:** A TaskPlan with subtasks organized for DAG execution.
