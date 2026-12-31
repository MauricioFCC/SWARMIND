<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.tools_sandbox.mcp_project_bridge`

In-process MCP bridge for inter-project communication.

## `ProjectRegistry`

Manages federated project knowledge files.

### `list\_projects() -> list[str]`

_Sin docstring._

### `status(project: str) -> dict[str, Any]`

_Sin docstring._

### `put(project: str, key: str, value: Any, tags: list[str] \| None = None) -> dict[str, Any]`

_Sin docstring._

### `get(project: str, key: str) -> Any`

_Sin docstring._

### `search(query: str = '', tag: str \| None = None, project: str \| None = None) -> list[dict[str, Any]]`

_Sin docstring._

## `InProcessMCPClient`

MCPClient-compatible adapter wrapping a ProjectRegistry.

### `connect(url: str = '') -> bool`

_Sin docstring._

### `connect\_stdio(command: str = '', args: list[str] \| None = None, env: dict[str, str] \| None = None) -> bool`

_Sin docstring._

### `is\_connected() -> bool`

_Sin docstring._

### `disconnect() -> None`

_Sin docstring._

### `list\_tools() -> list[MCPTool]`

_Sin docstring._

### `execute\_tool(tool\_name: str, params: dict[str, Any], timeout: int \| None = None) -> MCPResult`

_Sin docstring._

### `register\_project\_bridge(manager: Any, base\_dir: str \| Path \| None = None, enabled: bool = True) -> str`

Register the in-process project bridge as an MCP server in a manager.
