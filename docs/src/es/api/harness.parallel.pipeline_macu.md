<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.parallel.pipeline_macu`

PipelineMACU — DAG vivo con replanning continuo.

## `TaskStatus(Enum)`

Estado de un nodo en el DAG.

## `PipelineTask`

Nodo individual en el pipeline DAG.

## `PipelineResult`

Resultado de la ejecucion del pipeline completo.

## `PipelineMACU`

Orquestador DAG con replanning continuo (MACU).

### `add\_task(task: PipelineTask) -> str`

Agrega un nodo al DAG.

### `get\_ready\_tasks() -> list[PipelineTask]`

Retorna las tareas listas para ejecutar (ready frontier).

### `mark\_running(task\_id: str) -> bool`

Marca una tarea como RUNNING.

### `mark\_completed(task\_id: str, result: Any = None) -> list[PipelineTask]`

Marca una tarea como COMPLETED y actualiza dependencias.

### `mark\_failed(task\_id: str, error: str) -> None`

Marca una tarea como FAILED y sus dependientes como CANCELLED.

### `execute(dispatch\_fn: Callable[[PipelineTask], Any]) -> PipelineResult`

Ejecuta el pipeline completo.

### `get\_task(task\_id: str) -> PipelineTask \| None`

Retorna una tarea por su ID.

### `get\_status\_summary() -> dict[str, int]`

Retorna resumen de estados del pipeline.
