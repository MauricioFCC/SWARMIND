<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.tools_sandbox.mcp_catalog`

mcp\_catalog.py — acceso al catalogo MCP y mapeo tarea -> herramientas.

### `catalog\_servers() -> tuple[str, ...]`

Nombres de todos los servers del catalogo (SSOT), en orden.

**Retorna:** Tupla de nombres.

### `servers\_for\_task(task: str) -> tuple[str, ...]`

Selecciona los servers MCP aplicables a una tarea por keyword.

**Parámetros:**

- `task`: Descripcion de la tarea.

**Retorna:** Tupla de nombres de servers del catalogo que aplican (vacia si ninguno).

### `servers\_for\_skill(skill: str) -> tuple[str, ...]`

Servers MCP que aprovecha una skill (cableado skill <-> herramienta).

**Parámetros:**

- `skill`: Nombre del skill (p. ej. ``"reverse-engineering"``).

**Retorna:** Tupla de servers aplicables (vacia si la skill no declara herramientas).
