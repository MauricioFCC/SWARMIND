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

**Parámetros:**

- `tool\_name`: Name / identifier of the tool.
- `params`: Parameters dict passed to the tool.
- `timeout`: Optional per-call timeout (overrides default).

**Retorna:** ``SandboxResult`` with execution details.

### `validate\_output(output: Any, schema: dict[str, Any]) -> tuple[bool, str]`

Validate that an output value conforms to a JSON-like schema.

**Parámetros:**

- `output`: The value to validate.
- `schema`: Schema definition dict.

**Retorna:** ``(is\_valid, message)`` tuple.

### `run\_test(code: str, test\_type: str = 'pytest', timeout: int \| None = None) -> SandboxResult`

Run a test snippet in the sandbox.

**Parámetros:**

- `code`: The test code as a string.
- `test\_type`: Test runner type (``"pytest"``, ``"python"``).
- `timeout`: Optional per-call timeout.

**Retorna:** ``SandboxResult`` with execution details.

### `get\_execution\_log(limit: int = 50) -> list[dict[str, Any]]`

Return recent execution log entries.

**Parámetros:**

- `limit`: Maximum number of entries to return (newest first).

**Retorna:** List of log entry dicts.

### `clear\_log() -> None`

Clear the execution log.
