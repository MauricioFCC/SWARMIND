<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.task_orchestrator.helpers`

Helpers de Composition Root — enable\_cache / enable\_golden\_signals / etc.

### `enable\_cache(orchestrator: TaskOrchestrator, max\_tokens: int = 50000) -> None`

Habilitar ShapedCache en TaskOrchestrator (ADR-0018 Token Economics).

### `enable\_golden\_signals(orchestrator: TaskOrchestrator, \*\*kwargs) -> None`

Habilitar Golden Signals LLM en el tracker de telemetria (ADR-0034).

**Parámetros:**

- `orchestrator`: instancia activa de TaskOrchestrator.
- `\*\*kwargs`: parametros de costo para GoldenSignals
(cost\_input\_per\_1k, cost\_output\_per\_1k, cache\_read\_discount).

### `enable\_speculative\_tools(orchestrator: TaskOrchestrator, \*\*kwargs) -> None`

Habilitar Speculative Tool Execution (ADR-0034).

**Parámetros:**

- `orchestrator`: instancia activa de TaskOrchestrator.
- `\*\*kwargs`: argumentos para SpeculativeToolExecutor
(eligible\_tools, dry\_run).

### `run\_process\_message(orchestrator: TaskOrchestrator, message: str, force\_agent: str \| None = None) -> OrchestratorResult`

Ejecutar process\_message sincrono (wrapper asyncio.run).
