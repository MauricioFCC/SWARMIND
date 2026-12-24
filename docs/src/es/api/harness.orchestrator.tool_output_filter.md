<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.tool_output_filter`

tool\_output\_filter.py — Wrapper rtk: reduce el output bash que lee el agente (ADR-0076).

## `FilteredOutput`

Resultado de una ejecucion filtrada.

## `ToolOutputFilter`

Filtro de output bash con proxy rtk opt-in y metrica de ahorro.

### `run(cmd: list[str]) -> FilteredOutput`

Ejecuta el comando con reescritura rtk si aplica (1 sola ejecucion).
