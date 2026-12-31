<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.harness2.components`

Harness2-inspired editable components (8) for recursive harnessing.

## `HarnessComponent(str, Enum)`

_Sin docstring._

## `HarnessTree`

Editable harness as a dict of components -> payload.

### `get(component: str, default: Any = None) -> Any`

_Sin docstring._

### `set(component: str, value: Any) -> None`

_Sin docstring._

### `to\_dict() -> dict[str, Any]`

_Sin docstring._

### `from\_dict(data: dict[str, Any] \| None) -> HarnessTree`

_Sin docstring._

### `copy() -> HarnessTree`

_Sin docstring._

### `diff\_summary(base: HarnessTree, new: HarnessTree) -> dict[str, list[str]]`

Summarize added/removed/modified components between two trees.

### `autotrigger(tree: HarnessTree) -> list[str]`

Return names of skills/components auto-triggered by the tree (placeholder).
