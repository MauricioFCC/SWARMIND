<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.multi_harness.adapters.opencode_adapter`

OpenCodeAdapter — Adaptador nativo para OpenCode.

## `OpenCodeAdapter(HarnessConverter)`

Adaptador nativo para OpenCode (passthrough).

### `export\_agents(dry\_run: bool = False) -> ExportResult`

Verifica que los agentes existen (sin copiar).

**Retorna:** ExportResult con conteo de agentes encontrados.

### `export\_skills(dry\_run: bool = False) -> ExportResult`

Verifica que los skills existen (sin copiar).

**Retorna:** ExportResult con conteo de skills encontrados.

### `export\_config(dry\_run: bool = False) -> ExportResult`

Verifica que la configuracion existe (sin copiar).

**Retorna:** ExportResult indicando si opencode.json existe.

### `get\_stats() -> dict[str, int]`

Retorna estadisticas del proyecto OpenCode.

**Retorna:** Dict con num\_agents, num\_skills, num\_configs.
