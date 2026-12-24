<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.tools_sandbox.mcp_opencode`

mcp\_opencode.py — traduce la SSOT MCP del harness a la config de opencode.

### `env\_references(env: Mapping[str, Any] \| None) -> dict[str, str]`

Convierte ``env`` del YAML a referencias de entorno de opencode.

**Parámetros:**

- `env`: Mapa de variables del server (``KEY: "${VAR}"`` o valor literal).

**Retorna:** Mapa con ``${VAR}`` -> ``{env:VAR}`` (OpenCode) y literales intactos.

### `build\_server\_entry(server: Mapping[str, Any]) -> dict[str, Any]`

Traduce un server de la SSOT a una entrada ``mcp.servers`` de OpenCode.

**Parámetros:**

- `server`: Entrada del YAML (``name``/``transport``/``command``/``args``/
``env``/``url``).

**Retorna:** Entrada ``{type: local\|remote, ...}`` con ``disabled`` segun

**Retorna:** data:`DEFAULT\_ACTIVE`.

### `build\_mcp\_servers(servers: Iterable[Mapping[str, Any]]) -> dict[str, Any]`

Construye el mapa ``mcp.servers`` completo desde la lista de la SSOT.

**Parámetros:**

- `servers`: Lista de servers del YAML.

**Retorna:** Mapa ``nombre -> entrada`` listo para ``config["mcp"]["servers"]``.

### `merge\_into\_config(config: Mapping[str, Any], servers: Iterable[Mapping[str, Any]]) -> dict[str, Any]`

Inyecta ``mcp.servers`` en una config de OpenCode preservando el resto.

**Parámetros:**

- `config`: Config actual (dict) de ``opencode.json``/``.jsonc``.
- `servers`: Lista de servers de la SSOT.

**Retorna:** Nueva config con ``mcp.servers`` (no muta la original).

### `load\_servers(path: Path) -> list[dict[str, Any]]`

Carga la lista de servers de la SSOT MCP (YAML).

**Parámetros:**

- `path`: Ruta del YAML de servers.

**Retorna:** Lista de dicts con ``name``; vacia si el archivo falta o no tiene servers.

### `sync\_config\_file(path: Path, servers: Iterable[Mapping[str, Any]], dry\_run: bool = False) -> bool`

Escribe ``mcp.servers`` en una config de opencode (idempotente).

**Parámetros:**

- `path`: Ruta del ``opencode.json``/``.jsonc`` a parchear.
- `servers`: Lista de servers de la SSOT.
- `dry\_run`: Si True, no escribe.

**Retorna:** True si el archivo quedo (o quedaria) en sync; False si no se pudo leer

**Retorna:** un JSON valido (se conserva sin tocar).
