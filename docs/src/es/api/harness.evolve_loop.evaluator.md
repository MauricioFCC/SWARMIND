<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.evaluator`

C.A.S.E. response evaluator.

## `CASEValuation`

Score and feedback for a single C.A.S.E. dimension.

## `FullEvaluation`

Aggregated evaluation across all four C.A.S.E. dimensions.

### `to\_dict() -> dict[str, any]`

To dict.

## `CASEEvaluator`

Keyword & heuristic-based C.A.S.E. evaluator.

### `evaluate\_clarify(response: str) -> CASEValuation`

Evaluate how well the response clarifies / explores the problem.

**Retorna:** CASEValuation with score, feedback, and matched terms.

### `evaluate\_architect(response: str) -> CASEValuation`

Evaluate how well the response proposes structured architecture.

**Retorna:** CASEValuation with score, feedback, and matched terms.

### `evaluate\_solve(response: str) -> CASEValuation`

Evaluate how concretely the response provides implementation steps.

**Retorna:** CASEValuation with score, feedback, and matched terms.

### `evaluate\_evaluate(response: str) -> CASEValuation`

Evaluate how thoroughly the response reflects on trade-offs / risks.

**Retorna:** CASEValuation with score, feedback, and matched terms.

### `evaluate\_full(response: str) -> FullEvaluation`

Run all four C.A.S.E. evaluations and return the aggregate.

**Parámetros:**

- `response`: The agent's response text.

**Retorna:** A ``FullEvaluation`` with per-dimension and overall scores.
