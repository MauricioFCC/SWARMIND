<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.agent_dispatcher`

Agent Dispatcher — Skill-aware task routing.

## `AgentDispatcher(\_AgentDispatcherSkillsMixin)`

Dispatches tasks to agents with optional skill injection.

### `get\_stats() -> dict[str, Any]`

Return dispatch statistics.

### `reset\_stats() -> None`

Reset dispatch counters.

### `dispatch\_async(agent\_role: str, task\_description: str, vector\_store: Any \| None = None, plan\_context: dict[str, Any] \| None = None) -> dict[str, Any]`

Version ASYNC de dispatch(). Ejecuta en PARALELO:

**Parámetros:**

- `plan\_context`: Optional dict with plan info (from TaskOrchestrator).
         Includes: session\_id, plan\_summary, current\_level,
         previous\_results, communication\_log.

### `dispatch\_batch(tasks: list[tuple[str, str]], vector\_store: Any \| None = None) -> list[dict[str, Any]]`

Dispatch MULTIPLE tareas en PARALELO.
