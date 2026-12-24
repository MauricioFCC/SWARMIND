<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.locked_bench`

locked\_bench.py — banco bloqueado por Harness Card (SP-02).

## `BenchTask`

Tarea verificable del banco.

## `TrialResult`

Resultado de un trial.

## `LockedBenchReport`

Reporte agregado del banco bloqueado.

### `to\_dict() -> dict[str, object]`

Serializa el reporte a dict JSON-ready.

### `wilson\_interval(successes: int, total: int, z: float = Z\_95) -> tuple[float, float]`

Intervalo de confianza de Wilson para una proporción.

### `make\_demo\_tasks(count: int = DEFAULT\_TASK\_COUNT) -> tuple[BenchTask, ...]`

Crea ``count`` tareas aritméticas deterministas de ejemplo.

### `load\_tasks(path: Path) -> tuple[BenchTask, ...]`

Carga tareas desde JSONL.

### `run\_bench(tasks: tuple[BenchTask, ...] \| list[BenchTask], executor: BenchExecutor, \*, trials: int = 5, card\_id: str = '') -> LockedBenchReport`

Ejecuta el banco bloqueado y calcula pass rate + IC95%.

### `verify\_report(data: Mapping[str, object]) -> list[str]`

Valida la coherencia de un reporte serializado.
