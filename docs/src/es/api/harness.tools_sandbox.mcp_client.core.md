<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.tools_sandbox.mcp_client.core`

Clase principal ``MCPClient``.

## `MCPClient(\_ConnectionMixin, \_ToolsMixin)`

Client for connecting to MCP (Model Context Protocol) servers.

### `execute\_tool(tool\_name: str, params: dict[str, Any], timeout: int \| None = None) -> MCPResult`

Execute a tool on the MCP server.
