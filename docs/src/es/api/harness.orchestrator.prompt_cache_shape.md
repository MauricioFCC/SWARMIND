<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.prompt_cache_shape`

Cache-shape del prompt del coordinador (FR-A2, ADR-0103).

## `PromptBlock`

Bloque inmutable de un prompt (IMM: frozen dataclass).

### `build\_cache\_shaped\_prompt(blocks: list[PromptBlock]) -> str`

Ensambla el prompt con orden canonico y breakpoint de cache.

### `cache\_prefix(blocks: list[PromptBlock]) -> str`

Devuelve solo el prefijo estable cacheable (hasta el breakpoint).
