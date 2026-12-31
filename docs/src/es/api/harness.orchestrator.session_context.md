<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.session_context`

Session Context — Preserves execution state across iterations.

## `SessionState`

Full state of a work session.

### `to\_dict() -> dict`

_Sin docstring._

## `SessionContext`

Manages session state across user messages.

### `get\_or\_create(message: str, plan: TaskPlan) -> SessionState`

Get existing session for this message or create a new one.

**Parámetros:**

- `message`: The user message.
- `plan`: The TaskPlan (may be None for continuation messages).

**Retorna:** SessionState for this session.

### `get\_session(session\_id: str) -> SessionState \| None`

Get a session by ID.

### `get\_active() -> SessionState \| None`

Get the most recent active session.

### `mark\_subtask\_done(session: SessionState, subtask\_id: str, result: str = '') -> bool`

Mark a subtask as completed with its result.

**Parámetros:**

- `session`: The session state.
- `subtask\_id`: The subtask ID to mark done.
- `result`: The result/artifact from the subtask.

**Retorna:** True if the subtask was found and marked.

### `add\_message(session: SessionState, role: str, content: str) -> None`

Add a message to the session history.

### `get\_status(session: SessionState) -> str`

Get a human-readable status of the session.
