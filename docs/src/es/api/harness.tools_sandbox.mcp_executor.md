<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.tools_sandbox.mcp_executor`

Secure execution environment for MCP (Model Context Protocol) tools.

## `SandboxResult`

Result of a sandboxed tool execution.

### `to\_dict() -> dict[str, Any]`

To dict.

## `MCPExecutor`

Sandboxed executor for MCP tools.

### `execute\_tool(tool\_name: str, params: dict[str, Any], timeout: int \| None = None) -> SandboxResult`

Execute a tool in a sandboxed subprocess.

### `validate\_output(output: Any, schema: dict[str, Any]) -> tuple[bool, str]`

Validate that an output value conforms to a JSON-like schema.

### `run\_test(code: str, test\_type: str = 'pytest', timeout: int \| None = None) -> SandboxResult`

Run a test snippet in the sandbox.

### `get\_execution\_log(limit: int = 50) -> list[dict[str, Any]]`

Return recent execution log entries.

### `clear\_log() -> None`

Clear the execution log.
