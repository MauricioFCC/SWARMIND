<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.harness_critic`

Harness Critic — atribucion de fallos a causas harness-level + diffs locales.

## `HarnessCause`

Causa harness-level de un fallo (IMM: frozen dataclass).

## `HarnessDiff`

Diff local propuesto para una causa (IMM: frozen dataclass).

## `HarnessCritic`

Atribuye fallos a causas harness-level y propone diffs locales validados.

### `analyze(failure\_message: str, \*, component: str = '') -> HarnessCause`

Clasifica un fallo y construye su ``HarnessCause``.

### `propose(failures: list[str], \*, component: str = '') -> list[HarnessDiff]`

Agrupa fallos por causa y propone UN diff local por causa.

### `validate(diff: HarnessDiff, \*, before\_score: float, after\_score: float, held\_out\_delta: float = 0.0, regression\_tolerance: float = DEFAULT\_REGRESSION\_TOLERANCE) -> HarnessDiff`

Valida un diff con re-rollout (Pareto-aware + rollback safety).

### `pareto\_accept(\*, accuracy\_before: float, accuracy\_after: float, wall\_clock\_before: float, wall\_clock\_after: float) -> tuple[bool, str]`

Decide sobre la frontera Pareto accuracy x wall-clock.
