<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.scheduler.models`

Modelos del scheduler: ``ScheduledJob`` + ABC ``BaseScheduler``.

## `ScheduledJob`

Unified scheduled job supporting both SimpleScheduler and LanceScheduler schemas.

### `to\_dict() -> dict[str, Any]`

Serialize to dictionary, omitting empty fields for cleaner output.

### `from\_dict(data: dict[str, Any]) -> ScheduledJob`

Create from dictionary, filling defaults for missing keys.

## `BaseScheduler(ABC)`

Abstract base scheduler defining the common job-management API.

### `add\_job(\*args: Any, \*\*kwargs: Any) -> ScheduledJob`

Register a new job.

### `remove\_job(name: str) -> bool`

Remove a job by name.  Returns ``True`` if the job was removed.

### `list\_jobs() -> list[ScheduledJob]`

Return all registered jobs.

### `get\_job(name: str) -> ScheduledJob \| None`

Return a specific job by name, or ``None``.

### `stop() -> None`

Signal the scheduler to stop (thread-safe).
