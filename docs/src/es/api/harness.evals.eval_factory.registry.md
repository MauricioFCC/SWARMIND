<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.eval_factory.registry`

Registro de evaluaciones por capa del framework.

### `register\_layer\_evals(layer: str, \*evals: Callable[[], list[EvalResult]]) -> None`

Registra funciones de evaluacion para una capa especifica.

**Parámetros:**

- `layer`: Nombre de la capa (llm, rag, vectordb, agent, mcp, guardrails, integration).
- `evals`: Una o mas funciones callable que retornan list[EvalResult].

**Lanza:**

- `ValueError`: Si layer esta vacio.
- `TypeError`: Si algun eval no es callable.

### `run\_layer(layer: str) -> list[EvalResult]`

Ejecuta todas las evaluaciones registradas para una capa especifica.

**Parámetros:**

- `layer`: Nombre de la capa a evaluar (llm, rag, vectordb, agent, mcp, guardrails, integration).

**Retorna:** Lista de EvalResult obtenidos de las evaluaciones de la capa.

**Lanza:**

- `ValueError`: Si la capa no tiene evaluaciones registradas.

### `run\_all() -> EvalReport`

Ejecuta todas las evaluaciones de todas las capas registradas.

**Retorna:** EvalReport con los resultados de todas las capas disponibles.
