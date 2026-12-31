<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.consistency`

Consistency — Medicion de consistencia run-to-run (arXiv:2607.27942).

## `ConsistencyResult`

Resultado inmutable de la consistencia run-to-run de una tarea.

## `ConsistencyEvaluator`

Evaluador determinista de estabilidad run-to-run.

### `evaluate(task\_id: str, \*, runs: int = DEFAULT\_RUNS) -> ConsistencyResult`

Mide la consistencia run-to-run de una tarea.

**Parámetros:**

- `task\_id`: Identificador de la tarea (no vacio).
- `runs`: Numero de corridas (>= 1).

**Retorna:** ``ConsistencyResult`` con taxa, varianza, veredicto y notas.

**Lanza:**

- `ValueError`: Si ``task\_id`` esta vacio o ``runs`` < 1.

### `evaluate\_all(task\_ids: list[str], \*, runs: int = DEFAULT\_RUNS) -> list[ConsistencyResult]`

Mide la consistencia de varias tareas, preservando el orden.

**Parámetros:**

- `task\_ids`: Identificadores de tarea (no vacia).
- `runs`: Corridas por tarea (>= 1).

**Retorna:** Lista de ``ConsistencyResult`` en el mismo orden que ``task\_ids``.

**Lanza:**

- `ValueError`: Si ``task\_ids`` esta vacia.

### `report(results: Iterable[ConsistencyResult]) -> dict[str, float]`

Agrega los resultados en un resumen de estabilidad.

**Parámetros:**

- `results`: Resultados de consistencia a resumir.

**Retorna:** Diccionario con conteos ``stable``/``flaky``/``broken``,

**Retorna:** ``mean\_pass\_rate``, ``mean\_variance`` y ``consistency\_score``

**Retorna:** (todos 0.0 si no hay resultados).
