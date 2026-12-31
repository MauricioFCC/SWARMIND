<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.federation.task_protocol`

task\_protocol — Ciclo de vida de tareas federadas (ADR-0058).

## `TaskState(Enum)`

Estados del ciclo de vida A2A v1.0.

## `FederatedTask`

Tarea de delegación entre proyectos (inmutable).

### `create(origin\_project: str, target\_project: str, skill\_id: str, prompt: str) -> FederatedTask`

Crea una tarea en estado SUBMITTED con UUID nuevo.

**Parámetros:**

- `origin\_project`: Proyecto solicitante.
- `target\_project`: Proyecto ejecutor.
- `skill\_id`: Skill invocada de la card destino.
- `prompt`: Instrucción para el agente destino.

**Retorna:** FederatedTask nueva.

**Lanza:**

- `ValueError`: si algún campo textual es vacío
(WHAT vacío / WHY contrato / WHERE argumento).

### `transition(new\_state: TaskState) -> FederatedTask`

Retorna una copia con el nuevo estado (máquina de estados).

**Parámetros:**

- `new\_state`: Estado destino de la transición.

**Retorna:** Nueva instancia con updated\_at refrescado.

**Lanza:**

- `ValueError`: si se parte de un estado terminal o la transición
no es válida según A2A (WHAT ilegal / WHY lifecycle /
WHERE transición actual→nueva).

## `TaskStore`

Store persistente de tareas federadas (JSON por tarea).

### `save(task: FederatedTask) -> Path`

Persiste una tarea; si el ID ya existe, lanza (idempotencia).

**Parámetros:**

- `task`: Tarea a guardar.

**Retorna:** Ruta escrita.

**Lanza:**

- `ValueError`: si ya existe una tarea con ese ID
(WHAT duplicado / WHY idempotencia keep-first / WHERE store).

### `update(task\_id: str, new\_state: TaskState) -> FederatedTask`

Aplica una transición y persiste el resultado.

**Parámetros:**

- `task\_id`: ID de la tarea existente.
- `new\_state`: Estado destino.

**Retorna:** Tarea actualizada.

**Lanza:**

- `FileNotFoundError`: si el ID no existe (WHAT+WHY+WHERE).
- `ValueError`: si la transición es ilegal (delegado a transition()).

### `load(task\_id: str) -> FederatedTask`

Carga una tarea por ID.

**Parámetros:**

- `task\_id`: ID buscado.

**Retorna:** Tarea reconstruida.

**Lanza:**

- `FileNotFoundError`: si no existe (WHAT inexistente / WHY no se
puede actualizar lo que no existe / WHERE TaskStore.load).

### `list\_tasks(target\_project: str \| None = None) -> list[FederatedTask]`

Lista tareas, opcionalmente filtradas por proyecto destino.

**Parámetros:**

- `target\_project`: Filtro opcional por destino.

**Retorna:** Lista ordenada por created\_at ascendente.
