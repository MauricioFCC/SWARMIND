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

**Retorna:** Dict con resultados como lista.

### `wilson\_interval(successes: int, total: int, z: float = Z\_95) -> tuple[float, float]`

Intervalo de confianza de Wilson para una proporción.

**Parámetros:**

- `successes`: Aciertos (0..total).
- `total`: Observaciones (>0).
- `z`: Cuantil normal (1.96 para 95%).

**Retorna:** ``(low, high)`` acotado a [0, 1].

**Lanza:**

- `ValueError`: Si ``total <= 0``, ``successes`` fuera de rango o ``z <= 0``.

### `make\_demo\_tasks(count: int = DEFAULT\_TASK\_COUNT) -> tuple[BenchTask, ...]`

Crea ``count`` tareas aritméticas deterministas de ejemplo.

**Parámetros:**

- `count`: Número de tareas (>=1).

**Retorna:** Tupla de tareas ``arith-i``.

**Lanza:**

- `ValueError`: Si ``count < 1``.

### `load\_tasks(path: Path) -> tuple[BenchTask, ...]`

Carga tareas desde JSONL.

**Parámetros:**

- `path`: Archivo JSONL con ``task\_id``, ``prompt`` y opcionales.

**Retorna:** Tupla de ``BenchTask``.

**Lanza:**

- `ValueError`: Si el archivo está vacío o tiene JSON inválido.

### `run\_bench(tasks: tuple[BenchTask, ...] \| list[BenchTask], executor: BenchExecutor, \*, trials: int = 5, card\_id: str = '') -> LockedBenchReport`

Ejecuta el banco bloqueado y calcula pass rate + IC95%.

**Parámetros:**

- `tasks`: Tareas no vacías con ``task\_id`` único.
- `executor`: Callable determinista ``(task, trial) -> bool``.
- `trials`: Trials por tarea (>=1).
- `card\_id`: Identificador del harness fijado.

### `verify\_report(data: Mapping[str, object]) -> list[str]`

Valida la coherencia de un reporte serializado.

**Parámetros:**

- `data`: Dict de ``LockedBenchReport.to\_dict()``.

**Retorna:** Lista de incidencias (vacía si es válido).
