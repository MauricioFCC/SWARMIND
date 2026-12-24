<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.debate_orchestrator.orchestrator`

Orquestador de debates multi-agente (extraccion mecanica).

## `DebateOrchestrator(\_StrategiesMixin, \_AggregationMixin)`

Orchestrates multi-agent debate for complex tasks.

### `debate(task: str, agents: list[str], strategy: DebateStrategy = DebateStrategy.CONSENSUS, max\_rounds: int = 2, dispatch\_fn: DispatchFn \| None = None) -> DebateResult`

Execute a multi-agent debate and return the consolidated result.

**Parámetros:**

- `task`: The task or question to debate.
- `agents`: List of agent names (e.g. ``["builder", "scientist"]``).
- `strategy`: The debate strategy to use.
- `max\_rounds`: Maximum number of debate rounds (strategy-dependent).
- `dispatch\_fn`: Optional callable to obtain agent responses.
If omitted, a simple fallback is used (for testing).

**Retorna:** A DebateResult with the final answer and full debate history.

**Lanza:**

- `ValueError`: If the task is empty or fewer than 2 agents provided.

### `debate\_async(task: str, agents: list[str], strategy: DebateStrategy = DebateStrategy.CONSENSUS, max\_rounds: int = 2, dispatch\_fn: DispatchFn \| None = None, convergence\_threshold: float = CONVERGENCE\_THRESHOLD) -> DebateResult`

Ejecuta un debate multi-agente por la ruta asincrona.

**Parámetros:**

- `task`: Tarea o pregunta a debatir.
- `agents`: Nombres de agentes (minimo 2).
- `strategy`: Estrategia de debate a usar.
- `max\_rounds`: Maximo de rondas de debate.
- `dispatch\_fn`: Callable de dispatch opcional.
- `convergence\_threshold`: Umbral de convergencia (CONSENSUS).

**Retorna:** DebateResult con la respuesta final y el historial.

**Lanza:**

- `ValueError`: Si la tarea esta vacia o hay menos de 2 agentes.

### `consolidate(result: DebateResult) -> str`

Extract the final consolidated answer from a debate result.

**Parámetros:**

- `result`: A completed DebateResult.

**Retorna:** The final answer as a string.
