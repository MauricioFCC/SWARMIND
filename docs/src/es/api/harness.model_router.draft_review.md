<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.draft_review`

draft\_review.py — Draft local + review cloud por complejidad (ADR-0084).

## `ReviewPath(enum.Enum)`

Path del pipeline (enum inmutable).

## `DraftOutcome`

Resultado del pipeline draft-review.

## `DraftReviewer`

Pipeline draft-local + review-cloud con router de complejidad.

### `run(task: str) -> DraftOutcome`

Ejecuta el pipeline sobre la tarea.

**Parámetros:**

- `task`: Descripcion de la tarea (no vacia).

**Retorna:** DraftOutcome con output, path y tokens cloud.

**Lanza:**

- `ValueError`: Si la tarea esta vacia (WHAT+WHY+WHERE).
