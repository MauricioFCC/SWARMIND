<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.skill_loader.models`

Modelo de metadatos de skill: ``SkillInfo``.

## `SkillInfo`

Metadata about a loaded skill.

### `to\_tier1() -> str`

Tier 1: Solo name + description (~50 tokens).

### `to\_tier2() -> str`

Tier 2: Content with progressive disclosure markers.

### `to\_tier3() -> str`

Tier 3: Full content.
