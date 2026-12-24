<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.skill_loader.core`

Clase principal ``LazySkillLoader`` + factory ``create\_loader``.

## `LazySkillLoader(\_DiscoveryMixin, \_TierMixin)`

Carga progresiva de skills en 3 niveles.

### `get\_active\_skills\_context() -> str`

Build the context string for all currently active (loaded) skills.

**Retorna:** Formatted string for LLM context.

### `get\_loaded\_skill\_names(tier: int \| None = None) -> list[str]`

Get names of loaded skills, optionally filtered by tier.

### `detect\_domains(message: str) -> list[str]`

Detect which domains are relevant to a message.

**Parámetros:**

- `message`: The user message or task description.

**Retorna:** List of domain names ranked by relevance score.

### `record\_hit(skill\_name: str) -> None`

Record that a skill was invoked.

### `get\_skill(name: str) -> SkillInfo \| None`

Get skill info by name.

### `get\_stats() -> dict[str, Any]`

Return loader statistics.

### `create\_loader(skills\_dir: str = '.opencode/skills') -> LazySkillLoader`

Create a pre-configured LazySkillLoader.
