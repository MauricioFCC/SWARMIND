<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.agent_benchmark`

AgentBenchmark — Evaluacion de agentes con metricas estandarizadas.

## `BenchmarkResult`

Resultado de una evaluacion individual de agente.

## `AgentBenchmark`

Benchmark para evaluar agentes en tareas estandar.

### `evaluate(task: str, expected\_output: str \| None = None) -> BenchmarkResult`

Evaluar un agente en una tarea.

### `evaluate\_batch(tasks: list[str]) -> list[BenchmarkResult]`

Evaluar un lote de tareas secuencialmente.

### `get\_summary() -> dict[str, Any]`

Obtener resumen estadistico de todas las evaluaciones.
