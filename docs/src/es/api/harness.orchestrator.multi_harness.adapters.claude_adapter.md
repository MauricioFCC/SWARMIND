<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.multi_harness.adapters.claude_adapter`

ClaudeAdapter â€” Adaptador para Claude Code por Anthropic.

## `ClaudeAdapter(HarnessConverter)`

Adaptador para exportar agentes Swarmind a Claude Code.

### `export\_agents(dry\_run: bool = False) -> ExportResult`

Exporta agentes Swarmind a AGENTS.md + directorio .claude/agents/.

### `export\_skills(dry\_run: bool = False) -> ExportResult`

Exporta skills Swarmind a .claude/skills/.

### `export\_config(dry\_run: bool = False) -> ExportResult`

Genera .claude/settings.json con configuracion de Claude Code.
