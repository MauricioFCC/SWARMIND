<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.multi_harness.adapters.gemini_adapter`

GeminiAdapter â€” Adaptador para Gemini CLI de Google.

## `GeminiAdapter(HarnessConverter)`

Adaptador para exportar agentes Swarmind a Gemini CLI.

### `export\_agents(dry\_run: bool = False) -> ExportResult`

Exporta agentes Swarmind a .gemini/agents/.

**Parámetros:**

- `dry\_run`: Si es True, solo simula la operacion.

**Retorna:** ExportResult con el resultado.

### `export\_skills(dry\_run: bool = False) -> ExportResult`

Exporta skills Swarmind a .gemini/skills/.

**Parámetros:**

- `dry\_run`: Si es True, solo simula la operacion.

**Retorna:** ExportResult con el resultado.

### `export\_config(dry\_run: bool = False) -> ExportResult`

Genera .gemini/instructions.md con instrucciones de sistema.
