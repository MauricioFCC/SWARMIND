<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.eval_factory.models`

Modelos de datos del framework de evaluacion multi-capa.

## `EvalResult`

Resultado individual de una evaluacion sobre una capa del stack.

## `EvalSuite`

Suite de evaluaciones que se ejecutan como una unidad coherente.

### `run(concurrency: int = 1) -> EvalReport`

Ejecuta todas las evaluaciones de la suite y genera un reporte.

### `add\_eval(eval\_entry: EvalResult \| Callable[[], list[EvalResult]]) -> None`

Agrega una evaluacion a la suite en tiempo de construccion.

### `compare(other: EvalSuite) -> EvalDiff`

Compara los resultados de esta suite con otra, produciendo un diff.

## `EvalReport`

Reporte generado tras ejecutar una suite de evaluaciones.

### `from\_results(suite\_name: str, results: list[EvalResult], elapsed: float, latency\_per\_result: list[float] \| None = None) -> EvalReport`

Construye un EvalReport a partir de la lista de resultados y tiempo transcurrido.

## `EvalDiff`

Diferencias calculadas entre dos ejecuciones de evaluacion (before/after).
