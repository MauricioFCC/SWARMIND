<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.mcp_security_scan`

Scanner de configuracion MCP (ciclo 11.18 — OWASP MCP Top-10).

## `McpFinding`

Hallazgo inmutable de una auditoria MCP (orden determinista).

### `parse\_opencode\_jsonc(text: str) -> dict[str, object]`

Parsea JSONC de OpenCode (comentarios ``//``/``/\* \*/`,`, final).

**Lanza:**

- `ValueError`: Si el texto no es JSONC valido (con ``linea N``) o el
resultado no es un objeto JSON.

### `scan\_mcp\_config(config: Mapping[str, object]) -> tuple[McpFinding, ...]`

Audita servidores MCP contra el OWASP MCP Top-10 (ordenado).

**Parámetros:**

- `config`: Config parseada con la seccion ``mcp`` obligatoria.

**Retorna:** Tupla de ``McpFinding`` ordenada por (servidor, categoria).

**Lanza:**

- `ValueError`: Sin seccion ``mcp`` o con servidores malformados.
