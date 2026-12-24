<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.federation.task_protocol`

task\_protocol — Ciclo de vida de tareas federadas (ADR-0058).

## `TaskState(Enum)`

Estados del ciclo de vida A2A v1.0.

## `FederatedTask`

Tarea de delegación entre proyectos (inmutable).

### `create(origin\_project: str, target\_project: str, skill\_id: str, prompt: str) -> FederatedTask`

Crea una tarea en estado SUBMITTED con UUID nuevo.

### `transition(new\_state: TaskState) -> FederatedTask`

Retorna una copia con el nuevo estado (máquina de estados).

## `TaskStore`

Store persistente de tareas federadas (JSON por tarea).

### `save(task: FederatedTask) -> Path`

Persiste una tarea; si el ID ya existe, lanza (idempotencia).

### `update(task\_id: str, new\_state: TaskState) -> FederatedTask`

Aplica una transición y persiste el resultado.

### `load(task\_id: str) -> FederatedTask`

Carga una tarea por ID.

### `list\_tasks(target\_project: str \| None = None) -> list[FederatedTask]`

Lista tareas, opcionalmente filtradas por proyecto destino.
