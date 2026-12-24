<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.consistency`

Consistency — Medicion de consistencia run-to-run (arXiv:2607.27942).

## `ConsistencyResult`

Resultado inmutable de la consistencia run-to-run de una tarea.

## `ConsistencyEvaluator`

Evaluador determinista de estabilidad run-to-run.

### `evaluate(task\_id: str, \*, runs: int = DEFAULT\_RUNS) -> ConsistencyResult`

Mide la consistencia run-to-run de una tarea.

### `evaluate\_all(task\_ids: list[str], \*, runs: int = DEFAULT\_RUNS) -> list[ConsistencyResult]`

Mide la consistencia de varias tareas, preservando el orden.

### `report(results: Iterable[ConsistencyResult]) -> dict[str, float]`

Agrega los resultados en un resumen de estabilidad.
