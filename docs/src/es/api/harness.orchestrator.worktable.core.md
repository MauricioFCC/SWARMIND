<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.worktable.core`

Worktable — Debate multi-agente sobre calidad de software (core).

## `Worktable`

Mesa de Trabajo — Debate multi-agente sobre calidad de software.

### `compose\_agents(topic: str, available\_agents: list[str] \| None = None) -> list[dict[str, Any]]`

Componer agentes dinamicamente usando SkillBundler (SIGMA pattern).

**Parámetros:**

- `topic`: Tema del debate.
- `available\_agents`: Agentes disponibles para componer.

**Retorna:** Lista de perfiles de agente compuestos.

### `debate(topic: str, agents: list[str] \| None = None, rounds: int = 3, use\_bundler: bool = False, creative\_mode: bool = False) -> Compendium`

Ejecutar un debate completo sobre un tema.

### `get\_log() -> list[dict[str, Any]]`

Obtener el log completo del debate.

**Retorna:** Copia del log interno para evitar mutacion externa.

### `get\_positions() -> dict[str, AgentPosition]`

Obtener posiciones actuales de los agentes.
