# Spec - Servers MCP frontera (`ast-grep`, `repomix`) en el catalogo SSOT

> Estado: implementada (2026-12-23, ciclo 11.125).
> Dueno: `harness/tools_sandbox/mcp_servers.yaml`,
> `harness/tools_sandbox/mcp_catalog.py`, `harness/tests/test_mcp_*.py`.
> Research: `docs/research/frontier-2026-12-23-tools-tokens.md`.

## 1. Objetivo

Agregar al catalogo MCP verificado dos servers que reducen tokens/iteraciones:
`ast-grep` (busqueda estructural AST en vez de leer archivos) y `repomix`
(empaquetado del repo con conteo de tokens y modo sandbox), cableados a tareas y
skills, deshabilitados por defecto (sin red en tests).

## 2. Diseno

- `mcp_servers.yaml`: 2 entradas stdio `enabled: false`:
  - `ast-grep`: `uvx --from git+https://github.com/ast-grep/ast-grep-mcp
    ast-grep-server`; tools `dump_syntax_tree`, `test_match_code_rule`,
    `find_code`, `find_code_by_rule`.
  - `repomix`: `npx -y repomix --mcp --sandbox`; tools `pack_codebase`,
    `read_repomix_output`, `grep_repomix_output`, `file_system_read_file`,
    `file_system_read_directory`.
- `mcp_catalog.py`: keywords de tarea (`ast-grep`/estructural -> `ast-grep`;
  `repomix`/empaquetar/codebase -> `repomix`), `CATEGORIES["code"]` y
  `SKILL_TO_TOOLS["codebase-comprehension"]` / `"mcp-toolkit"`.
- El catalogo pasa de 27 a 29 servers; tests de registry/catalogo actualizados;
  ninguno habilitado por defecto.

## 3. Criterios de aceptacion

- **AC-MCP1**: `MCPManager` carga 29 servers sin red; `ast-grep` y `repomix`
  son stdio con command/args/tools no vacios y `enabled is False`.
- **AC-MCP2**: `servers_for_task("busca funciones con ast-grep")` incluye
  `ast-grep`; una tarea de empaquetar repo incluye `repomix`;
  `servers_for_skill("codebase-comprehension")` incluye ambos; todos los
  nombres devueltos existen en la SSOT.
- **AC-MCP3**: tools declaradas coinciden con las fuentes verificadas;
  `install_hint` documenta runtime; sin tool inventada.

## 4. Complejidad

`O(1)` por lookup en catalogos (dict/tuplas); tests sin red; coste de contexto
0 mientras esten deshabilitados.
