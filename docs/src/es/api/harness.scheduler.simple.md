<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.scheduler.simple`

``SimpleScheduler`` — scheduler basado en cron con persistencia JSON.

## `SimpleScheduler(BaseScheduler, JobStore)`

Cron-based task scheduler with JSON persistence.

### `add\_job(name: str, cron\_expr: str, task\_description: str) -> ScheduledJob`

Register a new scheduled job.

**Parámetros:**

- `name`: Unique identifier for the job.
- `cron\_expr`: Cron expression (e.g. ``'0 \*/2 \* \* \*'`` for every 2 hours).
- `task\_description`: Description of the task to execute.

**Retorna:** The newly created :class:`ScheduledJob`.

**Lanza:**

- `ValueError`: If a job with the same \*name\* already exists.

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
