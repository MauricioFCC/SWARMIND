<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.delegation_engine`

Delegation engine with UNIVERSAL auto-routing.

## `DelegationEngine(\_DelegationPlanMixin)`

Maps tasks and messages to the appropriate agent role.

### `delegate(task: Any) -> str`

Assign a task to the most appropriate agent based on its content.

### `auto\_route(message: str) -> str`

Auto-detecta el rol universal a partir del contenido del mensaje.

### `route\_message(message: str) -> str`

Enruta un mensaje al agente apropiado.

### `get\_agent\_capabilities() -> dict[str, list[str]]`

Return a dict mapping each agent name to its list of capabilities.

### `get\_agent\_for\_domain(domain: str) -> str`

Return the primary agent responsible for a given domain.

### `list\_agents() -> list[str]`

Return the list of all known agent names.

### `set\_task\_manager(task\_manager: TaskManager) -> None`

Attach a TaskManager instance after construction.
