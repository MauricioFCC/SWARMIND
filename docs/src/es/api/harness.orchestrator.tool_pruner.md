<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.tool_pruner`

tool\_pruner.py — Poda de herramientas por tarea (Search 9-13, ADR-0081).

## `PrunedTools`

Resultado de la poda de herramientas.

## `ToolPruner`

Podador de herramientas por relevancia a la tarea.

### `prune(task: str, available: list[str]) -> PrunedTools`

Poda las herramientas disponibles a las relevantes (max MAX\_TOOLS).

**Parámetros:**

- `task`: Descripcion de la tarea (no vacia).
- `available`: Herramientas candidatas (orden de preferencia base).

**Retorna:** PrunedTools con allowed (<= MAX\_TOOLS) y conteo podado.

**Lanza:**

- `ValueError`: Si la tarea esta vacia (WHAT+WHY+WHERE).

### `prune\_tools(task: str, available: list[str]) -> PrunedTools`

Poda funcional: score por keywords, top-MAX\_TOOLS.

**Parámetros:**

- `task`: Descripcion de la tarea (no vacia).
- `available`: Herramientas candidatas.

**Retorna:** PrunedTools con las mas relevantes primero.

**Lanza:**

- `ValueError`: Si la tarea esta vacia.
