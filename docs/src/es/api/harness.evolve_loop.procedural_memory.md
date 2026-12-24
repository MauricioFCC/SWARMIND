<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.procedural_memory`

Procedural Memory — auto-generacion de skills inspirada en agentes de memoria.

## `ProceduralSkill`

ProceduralSkill.

### `to\_markdown() -> str`

To markdown.

## `ProceduralMemory`

Stores and retrieves auto-generated skills.

### `register\_skill(name: str, description: str, steps: list[str], agent: str, tags: list[str] \| None = None, source\_task\_id: str = '') -> ProceduralSkill`

Register a new procedural skill and persist as .md file.

### `find\_skill(query: str) -> ProceduralSkill \| None`

Find a skill by exact name or partial match.

### `list\_skills() -> list[ProceduralSkill]`

List skills.

### `get\_skills\_for\_agent(agent: str) -> list[ProceduralSkill]`

Get skills for agent.

### `should\_auto\_register(tool\_call\_count: int, success: bool) -> bool`

Heuristic: register a procedural skill if a task took >3 tool calls
