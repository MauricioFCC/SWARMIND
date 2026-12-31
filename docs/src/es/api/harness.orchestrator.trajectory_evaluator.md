<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.trajectory_evaluator`

Agentic Trajectory Evaluator - auditoria de la eficiencia del DAG de ejecucion.

## `TrajectoryStep`

Nodo del DAG de ejecucion: una accion ejecutada por un agente.

### `to\_dict() -> dict[str, object]`

Serializa el paso como dict plano (JSON-serializable).

**Retorna:** dict con agent, action, duration\_ms, result, output\_tokens

**Retorna:** y dependencies.

## `TrajectoryReport`

Resultado de la evaluacion de una trayectoria completa.

### `to\_dict() -> dict[str, object]`

Serializa el reporte como dict plano (JSON-serializable).

**Retorna:** dict con todos los campos del reporte.

### `build\_judge\_prompt(task\_id: str, steps: list[TrajectoryStep]) -> str`

Construye el prompt del LLM-as-a-Judge con rubrica explicita.

**Parámetros:**

- `task\_id`: Identificador de la tarea a evaluar.
- `steps`: Pasos del DAG en orden cronologico.

**Retorna:** Prompt en espanol listo para enviar al judge.

## `TrajectoryEvaluator`

Evaluador de trayectorias: redundancia determinista + LLM-as-judge.

### `evaluate(task\_id: str, steps: list[TrajectoryStep]) -> TrajectoryReport`

Evalua una trayectoria y produce un TrajectoryReport.

**Parámetros:**

- `task\_id`: Identificador de la tarea evaluada.
- `steps`: Pasos del DAG en orden cronologico.

**Retorna:** TrajectoryReport con metricas, veredicto y recomendaciones.

**Lanza:**

- `ValueError`: Si steps esta vacio (WHAT+WHY+WHERE).

### `summarize(report: TrajectoryReport) -> str`

Genera un resumen de una linea legible del reporte.

**Parámetros:**

- `report`: TrajectoryReport producido por evaluate().

**Retorna:** String de una linea con metricas clave y el veredicto.
