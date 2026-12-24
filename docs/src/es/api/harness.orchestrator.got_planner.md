<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.got_planner`

GoTPlanner — Graph-of-Thought para razonamiento complejo multi-paso.

## `ExpandStrategy(str, Enum)`

Estrategia de expansion de pensamiento.

## `ConsolidateMethod(str, Enum)`

Metodo de consolidacion de caminos.

## `GoTPlanner`

Planificador Graph-of-Thought con 5 estrategias de expansion.

### `plan(task: str, max\_branches: int = EXPAND\_DEFAULT\_BRANCHES, max\_depth: int = 3, strategy: ExpandStrategy = ExpandStrategy.BFS) -> ThoughtGraph`

Construye un grafo de pensamientos para una tarea.

**Parámetros:**

- `task`: Descripcion de la tarea.
- `max\_branches`: Maximo de ramas por expansion.
- `max\_depth`: Profundidad maxima del grafo.
- `strategy`: Estrategia de expansion.

### `evaluate(thought: Thought, task: str = '', graph: ThoughtGraph \| None = None) -> float`

Evalua la calidad de un pensamiento.

**Parámetros:**

- `thought`: Pensamiento a evaluar.
- `task`: Tarea original (opcional).
- `graph`: Grafo completo (opcional, para metricas de novedad).

**Retorna:** Puntaje [0, 1].

### `prune(graph: ThoughtGraph, threshold: float = PRUNE\_DEFAULT\_THRESHOLD) -> ThoughtGraph`

Poda nodos debiles del grafo.

**Parámetros:**

- `graph`: Grafo a podar.
- `threshold`: Umbral de poda [0, 1].

**Retorna:** Nuevo grafo sin nodos debiles.

### `backtrack(graph: ThoughtGraph, thought\_id: str) -> Thought \| None`

Navega al ancestro valido mas cercano.

**Parámetros:**

- `graph`: Grafo actual.
- `thought\_id`: ID del nodo actual.

**Retorna:** Thought ancestro o None si no hay.

### `consolidate(graph: ThoughtGraph, method: ConsolidateMethod = ConsolidateMethod.BEST\_PATH) -> str`

Consolida el grafo en una solucion final.

**Parámetros:**

- `graph`: Grafo a consolidar.
- `method`: Metodo de consolidacion.

**Retorna:** Texto de la solucion consolidada.

### `get\_best\_path(graph: ThoughtGraph) -> list[Thought]`

Retorna el camino de mayor puntuacion desde raiz a hoja.

**Parámetros:**

- `graph`: Grafo a recorrer.

**Retorna:** Lista de Thoughts formando el mejor camino.

### `get\_stats() -> dict[str, int]`

Retorna estadisticas del planificador.

**Retorna:** Dict con total\_plans, total\_nodes\_created, total\_pruned.

## `GoTExecutor`

Ejecutor que orquesta planificacion, poda y consolidacion.

### `execute(task: str, max\_branches: int = 2, max\_depth: int = 3, prune\_threshold: float = 0.3) -> str`

Ejecuta el pipeline completo de GoT.

**Parámetros:**

- `task`: Tarea a resolver.
- `max\_branches`: Maximo de ramas.
- `max\_depth`: Profundidad maxima.
- `prune\_threshold`: Umbral de poda.

**Retorna:** Solucion consolidada.

### `execute\_stream(task: str, max\_branches: int = 2, max\_depth: int = 3) -> AsyncGenerator[str, None]`

Ejecuta el pipeline GoT en streaming.

**Parámetros:**

- `task`: Tarea a resolver.
- `max\_branches`: Maximo de ramas.
- `max\_depth`: Profundidad maxima.
