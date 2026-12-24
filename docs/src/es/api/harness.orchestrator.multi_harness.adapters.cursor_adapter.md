<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.multi_harness.adapters.cursor_adapter`

CursorAdapter â€” Adaptador para Cursor IDE.

## `CursorAdapter(HarnessConverter)`

Adaptador para exportar agentes Swarmind a Cursor IDE.

### `export\_agents(dry\_run: bool = False) -> ExportResult`

Exporta agentes Swarmind a .cursor/agents/.

**Parámetros:**

- `dry\_run`: Si es True, solo simula la operacion.

**Retorna:** ExportResult con el resultado.

### `export\_skills(dry\_run: bool = False) -> ExportResult`

Exporta skills Swarmind a .cursor/skills/.

**Parámetros:**

- `dry\_run`: Si es True, solo simula la operacion.

**Retorna:** ExportResult con el resultado.

### `export\_config(dry\_run: bool = False) -> ExportResult`

Genera .cursorrules con reglas de comportamiento Cursor.
