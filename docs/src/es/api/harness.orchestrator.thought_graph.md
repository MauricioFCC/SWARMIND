<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.thought_graph`

ThoughtGraph — Grafo de pensamientos para razonamiento multi-paso.

## `Thought`

Nodo individual en el grafo de pensamientos.

### `to\_dict() -> dict[str, Any]`

Serializa el pensamiento a diccionario.

## `ThoughtGraph`

Grafo aciclico dirigido (DAG) de pensamientos.

### `add\_thought(thought: Thought) -> None`

Agrega un nodo al grafo.

### `get\_children(thought\_id: str) -> list[Thought]`

Retorna los hijos directos de un nodo.

### `get\_parent(thought\_id: str) -> Thought \| None`

Retorna el padre de un nodo.

### `get\_path\_to\_root(thought\_id: str) -> list[Thought]`

Obtiene el camino desde la raiz hasta el nodo dado.

### `get\_leaves() -> list[Thought]`

Retorna todos los nodos hoja (sin hijos).

### `max\_depth() -> int`

Retorna la profundidad maxima del grafo.

### `node\_count() -> int`

Retorna el numero total de nodos.

### `to\_dict() -> dict[str, Any]`

Serializa el grafo completo a diccionario.
