<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.hitl_guard`

HITL Guard — Human-in-the-Loop approval for destructive actions.

## `HITLGuard`

Human-in-the-Loop guard that intercepts destructive actions and

### `check\_action(action: str, agent\_role: str = 'unknown') -> dict[str, Any]`

Check if an action requires human approval.

### `request\_approval(action: str, agent\_role: str = 'unknown', timeout: int \| None = None) -> bool`

Request human approval for a destructive action.

### `check\_and\_approve(action: str, agent\_role: str = 'unknown') -> bool`

Convenience method: check action and request approval if needed.

### `set\_mode(mode: str) -> None`

Set the HITL mode.
