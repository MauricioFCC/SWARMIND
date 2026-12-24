<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.harness2.spec`

Spec / adapter layer (Harness2-inspired).

## `RunView`

A single execution's observable trace.

### `to\_dict() -> dict[str, Any]`

_Sin docstring._

## `BenchmarkAdapter(Protocol)`

Adapter for a benchmark/task family.

### `surface() -> Any`

_Sin docstring._

### `validate\_tree(tree: Any) -> None`

_Sin docstring._

### `resolve\_prompts(base: str, overrides: dict[str, str] \| None = None) -> str`

Resolve a prompt with optional overrides.
