<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.scheduler.simple`

``SimpleScheduler`` — scheduler basado en cron con persistencia JSON.

## `SimpleScheduler(BaseScheduler, JobStore)`

Cron-based task scheduler with JSON persistence.

### `add\_job(name: str, cron\_expr: str, task\_description: str) -> ScheduledJob`

Register a new scheduled job.

### `remove\_job(name: str) -> bool`

Remove a scheduled job by name.

### `list\_jobs() -> list[ScheduledJob]`

Return all registered scheduled jobs.

### `get\_job(name: str) -> ScheduledJob \| None`

Return a specific job by name, or ``None``.

### `stop() -> None`

Signal the scheduler loop to stop at the next check cycle.

### `run\_due() -> list[str]`

Execute all jobs whose scheduled time has passed.

### `run\_loop(poll\_interval: int \| None = None) -> None`

Start the scheduler loop, checking for due jobs periodically.
