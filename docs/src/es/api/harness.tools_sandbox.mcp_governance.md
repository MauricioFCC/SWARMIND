<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.tools_sandbox.mcp_governance`

mcp\_governance — Capa de gobernanza para ejecución de herramientas MCP.

## `ToolPolicy`

Política de mínimo privilegio para un agente.

## `GovernanceDecision`

Resultado de una decisión de autorización.

## `AuditEntry`

Registro inmutable de un intento de ejecución de tool.

## `MCPGovernor`

Capa de control entre agentes y ``MCPManager``.

### `register\_policy(policy: ToolPolicy) -> None`

Registra (o reemplaza) la política de un agente.

### `unregister\_policy(agent\_id: str) -> None`

Elimina la política de un agente; pierde acceso a todas las tools.

### `get\_audit\_trail() -> tuple[AuditEntry, ...]`

Devuelve una vista inmutable del audit trail.

### `authorize(agent\_id: str, tool\_name: str) -> GovernanceDecision`

Valida si un agente puede invocar una tool.

### `execute(agent\_id: str, tool\_name: str, params: dict[str, Any], timeout: int \| None = None) -> Any`

Autoriza, audita y ejecuta una tool vía el manager.
