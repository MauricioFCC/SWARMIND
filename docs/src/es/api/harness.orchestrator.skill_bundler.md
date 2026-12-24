<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.skill_bundler`

SkillBundler — Dynamic Agent Composition from Skill Registry.

## `SkillBundler`

Componedor de agentes desde skills (patron SIGMA).

### `detect\_domain(task: str) -> str`

Detectar el dominio principal de una tarea por palabras clave.

**Parámetros:**

- `task`: Descripcion de la tarea.

**Retorna:** Dominio detectado (web, api, data, frontend, backend, etc.), o

**Retorna:** "general" si ninguna keyword matchea.

### `select\_skills(domain: str, task: str \| None = None) -> list[str]`

Selecciona skills del dominio con filtros y desempate por tarea.

**Parámetros:**

- `domain`: Dominio detectado (abstiene con ``[]`` si es desconocido).
- `task`: Tarea opcional para filtrado adicional y desempate.

**Retorna:** Lista de skills ordenadas; ``[]`` si el dominio es desconocido.

### `skill\_for\_agent(agent: str) -> str \| None`

Devuelve la skill homonima del agente si existe en el registry.

**Parámetros:**

- `agent`: Rol del agente elegido (p. ej. ``"evolve"``).

**Retorna:** Nombre de la skill si el registry la declara; ``None`` si no.

### `compose(task: str, available\_agents: list[str] \| None = None) -> list[AgentConfig]`

Componer configuraciones de agentes desde una descripcion de tarea.

**Parámetros:**

- `task`: Descripcion de la tarea a realizar.
- `available\_agents`: Agentes disponibles (default: builder, scientist, guardian, evolve).

**Retorna:** Lista de AgentConfig con agentes compuestos y sus skills asignados.

### `get\_skill\_description(skill\_name: str) -> str`

Obtener descripcion de un skill desde el registry.

### `list\_skills() -> list[str]`

Listar todos los skills disponibles sin near-duplicates.

### `list\_domains() -> list[str]`

Listar todos los dominios soportados.
