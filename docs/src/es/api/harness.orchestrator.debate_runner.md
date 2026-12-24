<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.debate_runner`

DebateRunner — logica de debate extraida de TaskOrchestrator (ADR-0017).

## `DebateRunner`

Ejecuta debates multi-agente delegando en DebateOrchestrator.

### `run\_debate(session\_id: str, task: str, agents: list[str] \| None = None, strategy: str = 'consensus', dispatch\_fn: callable \| None = None) -> DebateResult`

Ejecuta un debate multi-agente para una sesion con plantilla debate.

### `run\_debate\_async(session\_id: str, task: str, agents: list[str] \| None = None, strategy: str = 'consensus', dispatch\_fn: callable \| None = None, convergence\_threshold: float = CONVERGENCE\_THRESHOLD) -> DebateResult`

Ejecuta un debate multi-agente por la ruta asincrona.
