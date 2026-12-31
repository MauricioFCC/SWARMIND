<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.task_orchestrator.orchestrator`

Clase ``TaskOrchestrator`` — pipeline Plan-and-Execute async.

## `TaskOrchestrator(\_BroadcastingMixin)`

Orchestrates multi-agent task execution with Plan-and-Execute (async).

### `process\_message(message: str, force\_agent: str \| None = None) -> OrchestratorResult`

Procesa un mensaje a traves del pipeline completo de orquestacion.

**Parámetros:**

- `message`: The user's message.
- `force\_agent`: Optional forced agent (if user used @agent).

**Retorna:** OrchestratorResult with plan, context, and execution state.

### `process\_completion(session\_id: str, subtask\_id: str, result: str) -> OrchestratorResult`

Procesa la finalización de una subtask con self-healing (async).

**Parámetros:**

- `session\_id`: The session ID.
- `subtask\_id`: The completed subtask ID.
- `result`: The result/artifact from the subtask.

**Retorna:** OrchestratorResult for the next execution step.

### `get\_summary(session\_id: str \| None = None) -> str`

Resumen legible del progreso de la sesion (async).

### `get\_healing\_status(session\_id: str) -> dict \| None`

Estado de self-healing de una sesion (async).

### `run\_debate(session\_id: str, task: str, agents: list[str] \| None = None, strategy: str = 'consensus', dispatch\_fn: Callable[..., Any] \| None = None) -> DebateResult`

Ejecuta debate multi-agente delegando en DebateRunner (async).

### `run\_debate\_async(session\_id: str, task: str, agents: list[str] \| None = None, strategy: str = 'consensus', dispatch\_fn: Callable[..., Any] \| None = None, convergence\_threshold: float = CONVERGENCE\_THRESHOLD) -> DebateResult`

Ejecuta debate multi-agente por la ruta async nativa (async).

**Parámetros:**

- `session\_id`: ID de la sesion activa.
- `task`: Tarea original a debatir.
- `agents`: Agentes participantes. Si es None se extraen del plan.
- `strategy`: Estrategia de debate (``consensus`` por defecto).
- `dispatch\_fn`: Callable opcional ``(agent, task, context) -> str``.
- `convergence\_threshold`: Umbral de convergencia del consenso async.

**Retorna:** DebateResult con el resultado completo del debate.
