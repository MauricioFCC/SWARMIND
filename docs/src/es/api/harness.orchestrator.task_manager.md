<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.task_manager`

Task management module using LanceDB with SQLite fallback.

## `TransitionEntry`

TransitionEntry.

### `to\_dict() -> dict[str, Any]`

To dict.

### `from\_dict(data: dict[str, Any]) -> TransitionEntry`

From dict.

## `Task`

Task.

### `to\_dict() -> dict[str, Any]`

To dict.

### `from\_dict(data: dict[str, Any]) -> Task`

From dict.

## `PydanticTask`

Placeholder when pydantic is not installed — never instantiated.

### `from\_dict(data: dict[str, Any]) -> Task`

From dict.

## `TaskManager`

Gestiona tareas en SQLite (LanceDB se retiro, ADR-0111).

### `create\_task(title: str, description: str = '', agent\_assigned: str = '', status: str = 'pending', priority: int = 0) -> \_TaskModel`

Create a new task and persist it to the store.

### `read\_task(task\_id: str) -> \_TaskModel \| None`

Retrieve a single task by its ID.

### `update\_task(task\_id: str, \*\*updates: Any) -> \_TaskModel \| None`

Update fields on an existing task.

### `delete\_task(task\_id: str) -> bool`

Delete a task by ID. Returns True if a task was removed.

### `query\_by\_agent(agent: str) -> list[\_TaskModel]`

Return all tasks assigned to a specific agent.

### `list\_tasks(status: str \| None = None, agent: str \| None = None, limit: int = 100, offset: int = 0) -> list[\_TaskModel]`

List tasks with optional filtering by status and/or agent.

### `update\_status(task\_id: str, new\_status: str, reason: str = '') -> \_TaskModel \| None`

Update a task's status and log the transition automatically.

### `count\_tasks(status: str \| None = None) -> int`

Return the number of tasks, optionally filtered by status.

### `close() -> None`

Close the database connection if using SQLite fallback.
