<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.skill_generator`

Skill Generator — auto-creacion de skills inspirada en agentes de memoria.

## `SkillGenerator`

Generates and registers procedural skills from successful multi-step tasks.

### `generate\_skill(agent: str, task\_description: str, tool\_call\_count: int, success: bool, steps: list[str]) -> dict[str, Any] \| None`

Generate a skill if the heuristic is met.

### `find\_in\_registry(query: str) -> dict[str, Any] \| None`

Busca en el registry YAML la skill que mejor matchea los tokens de \*query\*.
