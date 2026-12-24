<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.multi_harness.adapters.codex_adapter`

CodexAdapter â€” Adaptador para Codex CLI de OpenAI.

## `CodexAdapter(HarnessConverter)`

Adaptador para exportar agentes Swarmind a Codex CLI.

### `export\_agents(dry\_run: bool = False) -> ExportResult`

Exporta agentes Swarmind a .codex/prompts/.

### `export\_skills(dry\_run: bool = False) -> ExportResult`

Exporta skills Swarmind a .codex/prompts/skills/.

### `export\_config(dry\_run: bool = False) -> ExportResult`

Genera .codex/config.toml con configuracion de Codex CLI.
