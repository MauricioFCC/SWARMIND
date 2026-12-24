<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.scheduler.lance`

``LanceScheduler`` — scheduler con schedule-lib, persistencia YAML y LanceDB.

## `LanceScheduler(BaseScheduler, JobStore)`

Job scheduler with YAML persistence and optional LanceDB logging.

### `add\_job(name: str, trigger: str, trigger\_value: str, command: str, max\_retries: int = 5) -> ScheduledJob`

Add a new scheduled job.

**Parámetros:**

- `name`: Unique job name.
- `trigger`: One of ``"cron"``, ``"interval"``, ``"once"``.
- `trigger\_value`: Depends on \*trigger\* type.
- `command`: The task to run.
- `max\_retries`: Max retry attempts (default 5).

**Retorna:** The newly created :class:`ScheduledJob`.

### `remove\_job(name: str) -> bool`

Remove a job by name.

**Retorna:** ``True`` if the job was found and removed.

### `list\_jobs() -> list[ScheduledJob]`

Return all registered jobs.

### `get\_job(name: str) -> ScheduledJob \| None`

Get a single job by name.

### `stop() -> None`

Signal the scheduler loop to stop.

### `run\_scheduler() -> None`

Start the scheduler loop in a background daemon thread.
