<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.hitl_guard`

HITL Guard — Human-in-the-Loop approval for destructive actions.

## `HITLGuard`

Human-in-the-Loop guard that intercepts destructive actions and

### `check\_action(action: str, agent\_role: str = 'unknown') -> dict[str, Any]`

Check if an action requires human approval.

**Parámetros:**

- `action`: The action string to check (e.g. SQL query, shell command).
- `agent\_role`: The agent proposing the action.

**Retorna:** Dict with keys approved, reason, action and agent\_role.

### `request\_approval(action: str, agent\_role: str = 'unknown', timeout: int \| None = None) -> bool`

Request human approval for a destructive action.

**Parámetros:**

- `action`: The action to approve.
- `agent\_role`: The agent proposing the action.
- `timeout`: Timeout in seconds (default: 300 / config value).

**Retorna:** True if approved, False if rejected or timed out.

### `check\_and\_approve(action: str, agent\_role: str = 'unknown') -> bool`

Convenience method: check action and request approval if needed.

**Parámetros:**

- `action`: The action to check.
- `agent\_role`: The agent proposing the action.

**Retorna:** True if the action is approved or safe.

### `set\_mode(mode: str) -> None`

Set the HITL mode.
