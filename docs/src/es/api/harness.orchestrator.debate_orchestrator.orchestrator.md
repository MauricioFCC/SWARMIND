<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.debate_orchestrator.orchestrator`

Orquestador de debates multi-agente (extraccion mecanica).

## `DebateOrchestrator(\_StrategiesMixin, \_AggregationMixin)`

Orchestrates multi-agent debate for complex tasks.

### `debate(task: str, agents: list[str], strategy: DebateStrategy = DebateStrategy.CONSENSUS, max\_rounds: int = 2, dispatch\_fn: DispatchFn \| None = None) -> DebateResult`

Execute a multi-agent debate and return the consolidated result.

### `debate\_async(task: str, agents: list[str], strategy: DebateStrategy = DebateStrategy.CONSENSUS, max\_rounds: int = 2, dispatch\_fn: DispatchFn \| None = None, convergence\_threshold: float = CONVERGENCE\_THRESHOLD) -> DebateResult`

Ejecuta un debate multi-agente por la ruta asincrona.

### `consolidate(result: DebateResult) -> str`

Extract the final consolidated answer from a debate result.
