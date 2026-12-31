<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.prompt_cache_shape`

Cache-shape del prompt del coordinador (FR-A2, ADR-0103).

## `PromptBlock`

Bloque inmutable de un prompt (IMM: frozen dataclass).

### `build\_cache\_shaped\_prompt(blocks: list[PromptBlock]) -> str`

Ensambla el prompt con orden canonico y breakpoint de cache.

**Parámetros:**

- `blocks`: Bloques del prompt (cualquier orden de entrada).

**Retorna:** Prompt ensamblado, con ``\n\n`` entre bloques y el breakpoint

**Retorna:** insertado tras el ultimo bloque estable.

### `cache\_prefix(blocks: list[PromptBlock]) -> str`

Devuelve solo el prefijo estable cacheable (hasta el breakpoint).

**Parámetros:**

- `blocks`: Bloques del prompt (cualquier orden de entrada).

**Retorna:** Cadena con los bloques estables (tools+system+static) seguida del

**Retorna:** breakpoint, o cadena vacia si no hay bloques estables.
