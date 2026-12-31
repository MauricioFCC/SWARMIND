<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.harness2.tree`

Harness tree validation (Harness2-inspired).

## `TreeValidationError(ValueError)`

Raised when a harness tree fails validation.

### `validate(tree: HarnessTree \| dict[str, Any], \*, allow\_subagents: bool = True, reserved\_scripts: frozenset[str] \| None = None) -> None`

Validate a harness tree.
