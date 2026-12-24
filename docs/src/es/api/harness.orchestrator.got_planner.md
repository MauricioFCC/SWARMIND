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

### `evaluate(thought: Thought, task: str = '', graph: ThoughtGraph \| None = None) -> float`

Evalua la calidad de un pensamiento.

### `prune(graph: ThoughtGraph, threshold: float = PRUNE\_DEFAULT\_THRESHOLD) -> ThoughtGraph`

Poda nodos debiles del grafo.

### `backtrack(graph: ThoughtGraph, thought\_id: str) -> Thought \| None`

Navega al ancestro valido mas cercano.

### `consolidate(graph: ThoughtGraph, method: ConsolidateMethod = ConsolidateMethod.BEST\_PATH) -> str`

Consolida el grafo en una solucion final.

### `get\_best\_path(graph: ThoughtGraph) -> list[Thought]`

Retorna el camino de mayor puntuacion desde raiz a hoja.

### `get\_stats() -> dict[str, int]`

Retorna estadisticas del planificador.

## `GoTExecutor`

Ejecutor que orquesta planificacion, poda y consolidacion.

### `execute(task: str, max\_branches: int = 2, max\_depth: int = 3, prune\_threshold: float = 0.3) -> str`

Ejecuta el pipeline completo de GoT.

### `execute\_stream(task: str, max\_branches: int = 2, max\_depth: int = 3) -> AsyncGenerator[str, None]`

Ejecuta el pipeline GoT en streaming.
