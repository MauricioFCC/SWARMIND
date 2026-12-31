<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.task_planner.models`

Estructuras de datos del planner — ``SubTask`` y ``TaskPlan`` (DAG).

## `SubTask`

A single atomic subtask in the execution plan.

### `to\_dict() -> dict`

_Sin docstring._

## `TaskPlan`

A complete execution plan with DAG structure.

### `to\_dict() -> dict`

_Sin docstring._

### `get\_levels() -> list[list[SubTask]]`

Group subtasks into execution levels (topological sort).

### `get\_pending() -> list[SubTask]`

Get subtasks that are not yet completed and whose deps are met.

### `get\_next\_level() -> list[SubTask]`

Get the next level of subtasks ready for execution.

### `mark\_completed(subtask\_id: str, result: str = '') -> None`

Mark a subtask as completed with its result.

### `get\_current\_level\_num() -> int`

Get the 0-based index of the current execution level.

### `is\_complete() -> bool`

Check if all subtasks are complete.

### `get\_summary() -> str`

Human-readable summary of plan status.
