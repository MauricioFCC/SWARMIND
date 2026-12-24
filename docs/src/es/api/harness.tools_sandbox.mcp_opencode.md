<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.tools_sandbox.mcp_opencode`

mcp\_opencode.py — traduce la SSOT MCP del harness a la config de opencode.

### `env\_references(env: Mapping[str, Any] \| None) -> dict[str, str]`

Convierte ``env`` del YAML a referencias de entorno de opencode.

### `build\_server\_entry(server: Mapping[str, Any]) -> dict[str, Any]`

Traduce un server de la SSOT a una entrada ``mcp.servers`` de OpenCode.

### `build\_mcp\_servers(servers: Iterable[Mapping[str, Any]]) -> dict[str, Any]`

Construye el mapa ``mcp.servers`` completo desde la lista de la SSOT.

### `merge\_into\_config(config: Mapping[str, Any], servers: Iterable[Mapping[str, Any]]) -> dict[str, Any]`

Inyecta ``mcp.servers`` en una config de OpenCode preservando el resto.

### `load\_servers(path: Path) -> list[dict[str, Any]]`

Carga la lista de servers de la SSOT MCP (YAML).

### `sync\_config\_file(path: Path, servers: Iterable[Mapping[str, Any]], dry\_run: bool = False) -> bool`

Escribe ``mcp.servers`` en una config de opencode (idempotente).
