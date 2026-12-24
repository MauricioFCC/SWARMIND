<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.trajectory_evaluator`

Agentic Trajectory Evaluator - auditoria de la eficiencia del DAG de ejecucion.

## `TrajectoryStep`

Nodo del DAG de ejecucion: una accion ejecutada por un agente.

### `to\_dict() -> dict[str, object]`

Serializa el paso como dict plano (JSON-serializable).

## `TrajectoryReport`

Resultado de la evaluacion de una trayectoria completa.

### `to\_dict() -> dict[str, object]`

Serializa el reporte como dict plano (JSON-serializable).

### `build\_judge\_prompt(task\_id: str, steps: list[TrajectoryStep]) -> str`

Construye el prompt del LLM-as-a-Judge con rubrica explicita.

## `TrajectoryEvaluator`

Evaluador de trayectorias: redundancia determinista + LLM-as-judge.

### `evaluate(task\_id: str, steps: list[TrajectoryStep]) -> TrajectoryReport`

Evalua una trayectoria y produce un TrajectoryReport.

### `summarize(report: TrajectoryReport) -> str`

Genera un resumen de una linea legible del reporte.
