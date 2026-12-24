<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.tools_sandbox.mcp_manager_config`

Tipos y validacion de configuracion de servidores MCP.

## `MCPConfigError(ValueError)`

Error de configuración de un servidor MCP (transporte/endpoint inválido).

## `MCPServerConfig`

Configuración de un servidor MCP con transporte dual (http/stdio).

### `is\_stdio() -> bool`

Indica si el servidor usa transporte stdio (subproceso).

**Retorna:** True si ``transport == "stdio"``; False si es http.
