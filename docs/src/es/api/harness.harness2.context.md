<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.harness2.context`

Evidence context builder (Harness2-inspired).

### `build(ctx\_dir: Path, task\_id: str, rollouts: Sequence[RunView], \*, pool: Sequence[tuple[str, Path, RunView \| None]] \| None = None, decisions: dict[str, str] \| None = None) -> HarnessTree`

Build an evidence context tree from rollouts (deterministic).

### `mission(tree: HarnessTree, \*, job: str = '') -> str`

Produce a mission string for the proposer from an evidence tree.
