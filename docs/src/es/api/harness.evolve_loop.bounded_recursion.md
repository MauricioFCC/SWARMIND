<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.bounded_recursion`

Recursion acotada para el harness (Spec recursive-harness-optimization).

## `RecursionBudget`

Presupuesto de recursos para una recursion.

### `exhausted() -> bool`

Indica si se agoto algun limite.

### `record(tokens: int = 0, depth: int = 1) -> None`

Registra consumo de recursos.

## `BoundedRecursion`

Controlador de recursion acotada con early-stopping.

### `run(initial: Any = None) -> dict[str, Any]`

Ejecuta la recursion acotada.

**Parámetros:**

- `initial`: Estado inicial pasado a score\_fn en depth 0.

**Retorna:** Dict con best\_score, best\_depth, history, stopped\_reason.
