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

**Parámetros:**

- `policy`: Política de mínimo privilegio del agente.

### `unregister\_policy(agent\_id: str) -> None`

Elimina la política de un agente; pierde acceso a todas las tools.

**Parámetros:**

- `agent\_id`: Identificador del agente.

### `get\_audit\_trail() -> tuple[AuditEntry, ...]`

Devuelve una vista inmutable del audit trail.

**Retorna:** Tupla de entradas en orden cronológico.

### `authorize(agent\_id: str, tool\_name: str) -> GovernanceDecision`

Valida si un agente puede invocar una tool.

**Parámetros:**

- `agent\_id`: Identificador del agente.
- `tool\_name`: Nombre de la tool solicitada.

**Retorna:** Decisión con veredicto y motivo.

### `execute(agent\_id: str, tool\_name: str, params: dict[str, Any], timeout: int \| None = None) -> Any`

Autoriza, audita y ejecuta una tool vía el manager.

**Parámetros:**

- `agent\_id`: Identificador del agente.
- `tool\_name`: Nombre de la tool.
- `params`: Parámetros de la tool (solo sus claves se auditan).
- `timeout`: Timeout opcional en segundos para la ejecución.

**Retorna:** El ``MCPResult`` producido por el manager si fue autorizado.

**Lanza:**

- `PermissionError`: Si la autorización deniega la llamada.
