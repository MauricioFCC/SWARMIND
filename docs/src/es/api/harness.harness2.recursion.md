<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.harness2.recursion`

Parallel and sequential task-level recursion (Harness2-inspired).

## `Stage`

_Sin docstring._

## `ModeResult`

_Sin docstring._

### `parallel\_recursion(\*, task\_id: str, k: int, base\_harness: HarnessTree, proposer: Proposer, executor: Callable[[str, Any], Any], job: str = 'improve harness', improvement: Any = None) -> ModeResult`

Parallel recursion: probe k general + k domain candidates, compose k.

### `sequential\_recursion(\*, task\_id: str, k: int, base\_harness: HarnessTree, proposer: Proposer, executor: Callable[[str, Any], Any], job: str = 'improve harness', improvement: Any = None) -> ModeResult`

Sequential recursion: refine through k successive PPC steps.
