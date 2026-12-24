<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.agent_dispatcher_support`

Soporte de AgentDispatcher: constantes, veto duro e herencia de skills.

### `hard\_veto\_score(description: str, task\_text: str, \*, veto\_context\_chars: int = VETO\_CONTEXT\_CHARS, veto\_token\_match: int = VETO\_TOKEN\_MATCH) -> float`

Puntua si una description veta la tarea por anti-trigger (0.0 = veta).

### `apply\_hard\_veto(skills\_list: list[Any], task\_text: str) -> list[Any]`

Filtra los candidatos que la tarea activa via anti-trigger.
