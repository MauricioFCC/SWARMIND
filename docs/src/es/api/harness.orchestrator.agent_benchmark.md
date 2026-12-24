<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.agent_benchmark`

AgentBenchmark — Evaluacion de agentes con metricas estandarizadas.

## `BenchmarkResult`

Resultado de una evaluacion individual de agente.

## `AgentBenchmark`

Benchmark para evaluar agentes en tareas estandar.

### `evaluate(task: str, expected\_output: str \| None = None) -> BenchmarkResult`

Evaluar un agente en una tarea.

**Parámetros:**

- `task`: Descripcion de la tarea a ejecutar.
- `expected\_output`: Texto esperado en la salida del agente.
             Si se provee, se usa para calcular el score.

**Retorna:** BenchmarkResult con el resultado de la evaluacion.

**Lanza:**

- `ValueError`: Si la tarea es vacia o invalida.

### `evaluate\_batch(tasks: list[str]) -> list[BenchmarkResult]`

Evaluar un lote de tareas secuencialmente.

**Parámetros:**

- `tasks`: Lista de descripciones de tareas.

**Retorna:** Lista de BenchmarkResult, uno por tarea.

### `get\_summary() -> dict[str, Any]`

Obtener resumen estadistico de todas las evaluaciones.

**Retorna:** Diccionario con:

**Retorna:** - avg\_score: puntaje promedio

**Retorna:** - total\_time: tiempo total acumulado

**Retorna:** - total\_tokens: tokens totales consumidos

**Retorna:** - success\_rate: tasa de exito (0.0 - 1.0)
