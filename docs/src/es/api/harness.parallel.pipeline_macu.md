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

**Parámetros:**

- `task`: Tarea a agregar.

**Retorna:** task\_id de la tarea agregada.

**Lanza:**

- `ValueError`: Si task\_id ya existe o dependencia ciclica.

### `get\_ready\_tasks() -> list[PipelineTask]`

Retorna las tareas listas para ejecutar (ready frontier).

**Retorna:** Lista de tareas con status READY.

### `mark\_running(task\_id: str) -> bool`

Marca una tarea como RUNNING.

**Parámetros:**

- `task\_id`: ID de la tarea.

**Retorna:** True si se marco exitosamente.

### `mark\_completed(task\_id: str, result: Any = None) -> list[PipelineTask]`

Marca una tarea como COMPLETED y actualiza dependencias.

**Parámetros:**

- `task\_id`: ID de la tarea completada.
- `result`: Resultado de la ejecucion.

**Retorna:** Lista de nuevas tareas generadas por replanning (si aplica).

### `mark\_failed(task\_id: str, error: str) -> None`

Marca una tarea como FAILED y sus dependientes como CANCELLED.

**Parámetros:**

- `task\_id`: ID de la tarea fallida.
- `error`: Mensaje de error.

### `execute(dispatch\_fn: Callable[[PipelineTask], Any]) -> PipelineResult`

Ejecuta el pipeline completo.

**Parámetros:**

- `dispatch\_fn`: Funcion que ejecuta una tarea.
Recibe PipelineTask, retorna Any (resultado).

**Retorna:** PipelineResult con el resumen de ejecucion.

### `get\_task(task\_id: str) -> PipelineTask \| None`

Retorna una tarea por su ID.

**Parámetros:**

- `task\_id`: ID de la tarea.

**Retorna:** PipelineTask o None.

### `get\_status\_summary() -> dict[str, int]`

Retorna resumen de estados del pipeline.

**Retorna:** Dict con conteo por status.
