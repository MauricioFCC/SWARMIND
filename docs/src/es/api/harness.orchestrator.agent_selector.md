<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.agent_selector`

agent\_selector.py — Seleccion inteligente de agentes por tarea.

## `ActivationLevel(str, Enum)`

Nivel de activacion de agentes.

## `AgentSelector`

Selecciona los agentes necesarios para una tarea.

### `select(message: str, skill: str = 'general', abstain: bool = True) -> list[str]`

Selecciona agentes basado en el mensaje y evidencia si la hay.

**Parámetros:**

- `message`: Tarea del usuario.
- `skill`: Skill para el re-rank de competencia (default "general").
- `abstain`: Si True, fuera de dominio devuelve `[]`; si False fuerza
`builder` por retrocompatibilidad.

**Retorna:** Lista de agentes a activar (vacia si abstention).

### `estimate\_tokens\_saved(message: str) -> dict[str, int]`

Estima tokens ahorrados vs SWARM completo.
