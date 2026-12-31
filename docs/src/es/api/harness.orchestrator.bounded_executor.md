<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.bounded_executor`

bounded\_executor.py — Bulkhead + backpressure + watchdog (ADR-0093, OTP lite).

## `ShedPolicy(enum.Enum)`

Politica de descarte con cola llena (enum inmutable).

## `ShedLoad(Exception)`

Carga descartada por backpressure (cola llena).

## `BatchOutcome`

Resultado de un batch acotado.

## `BoundedParallelExecutor`

Pool acotado con shed + watchdog por tarea.

### `metrics() -> dict[str, int]`

Snapshot de metricas (ejecutadas, shed, timeouts).

**Retorna:** Dict con contadores (thread-safe).

### `map(tasks: list[Callable[[], str]], timeout\_s: float = 30.0) -> BatchOutcome`

Ejecuta tareas con cotas, shed y watchdog.

**Parámetros:**

- `tasks`: Callables sin args (workers).
- `timeout\_s`: Deadline por tarea (watchdog, > 0).

**Retorna:** BatchOutcome con resultados, shed y timeouts.
