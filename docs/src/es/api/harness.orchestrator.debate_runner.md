<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.debate_runner`

DebateRunner — logica de debate extraida de TaskOrchestrator (ADR-0017).

## `DebateRunner`

Ejecuta debates multi-agente delegando en DebateOrchestrator.

### `run\_debate(session\_id: str, task: str, agents: list[str] \| None = None, strategy: str = 'consensus', dispatch\_fn: callable \| None = None) -> DebateResult`

Ejecuta un debate multi-agente para una sesion con plantilla debate.

**Parámetros:**

- `session\_id`: ID de la sesion activa.
- `task`: Tarea original a debatir.
- `agents`: Lista de agentes; si es None, se extraen del plan.
- `strategy`: ``'consensus'``, ``'critique'`` o ``'deliberation'``.
- `dispatch\_fn`: Callable opcional para obtener respuestas.

**Retorna:** DebateResult con el resultado completo del debate.

**Lanza:**

- `ValueError`: Si la sesion ``session\_id`` no existe.

### `run\_debate\_async(session\_id: str, task: str, agents: list[str] \| None = None, strategy: str = 'consensus', dispatch\_fn: callable \| None = None, convergence\_threshold: float = CONVERGENCE\_THRESHOLD) -> DebateResult`

Ejecuta un debate multi-agente por la ruta asincrona.

**Parámetros:**

- `session\_id`: ID de la sesion activa.
- `task`: Tarea original a debatir.
- `agents`: Agentes; si es None se extraen del plan de la sesion.
- `strategy`: ``'consensus'``, ``'critique'`` o ``'deliberation'``.
- `dispatch\_fn`: Callable opcional de dispatch.
- `convergence\_threshold`: Umbral de convergencia del consenso.

**Retorna:** DebateResult con el resultado completo del debate.

**Lanza:**

- `ValueError`: Si la sesion ``session\_id`` no existe.
