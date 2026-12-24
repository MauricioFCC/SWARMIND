<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.skill_bundler`

SkillBundler — Dynamic Agent Composition from Skill Registry.

## `SkillBundler`

Componedor de agentes desde skills (patron SIGMA).

### `detect\_domain(task: str) -> str`

Detectar el dominio principal de una tarea por palabras clave.

### `select\_skills(domain: str, task: str \| None = None) -> list[str]`

Selecciona skills del dominio con filtros y desempate por tarea.

### `skill\_for\_agent(agent: str) -> str \| None`

Devuelve la skill homonima del agente si existe en el registry.

### `compose(task: str, available\_agents: list[str] \| None = None) -> list[AgentConfig]`

Componer configuraciones de agentes desde una descripcion de tarea.

### `get\_skill\_description(skill\_name: str) -> str`

Obtener descripcion de un skill desde el registry.

### `list\_skills() -> list[str]`

Listar todos los skills disponibles sin near-duplicates.

### `list\_domains() -> list[str]`

Listar todos los dominios soportados.
