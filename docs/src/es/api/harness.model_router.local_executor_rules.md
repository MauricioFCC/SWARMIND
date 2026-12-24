<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.local_executor_rules`

Constantes, reglas de tarea cerrada y resultado del ``LocalExecutor``.

## `LocalExecutionResult`

Resultado de un intento de ejecucion local.

### `is\_closed\_task(task: str) -> bool`

Detecta si la tarea es cerrada (segura para ejecucion local).

**Parámetros:**

- `task`: Descripcion de la tarea (case-insensitive).

**Retorna:** True si matchea la allowlist de tareas cerradas sin contexto financiero.
