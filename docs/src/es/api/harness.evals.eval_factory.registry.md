<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.eval_factory.registry`

Registro de evaluaciones por capa del framework.

### `register\_layer\_evals(layer: str, \*evals: Callable[[], list[EvalResult]]) -> None`

Registra funciones de evaluacion para una capa especifica.

### `run\_layer(layer: str) -> list[EvalResult]`

Ejecuta todas las evaluaciones registradas para una capa especifica.

### `run\_all() -> EvalReport`

Ejecuta todas las evaluaciones de todas las capas registradas.
