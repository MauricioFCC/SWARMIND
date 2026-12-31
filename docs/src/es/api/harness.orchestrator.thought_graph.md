<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.thought_graph`

ThoughtGraph — Grafo de pensamientos para razonamiento multi-paso.

## `Thought`

Nodo individual en el grafo de pensamientos.

### `to\_dict() -> dict[str, Any]`

Serializa el pensamiento a diccionario.

**Retorna:** Dict con id, content, parent\_id, score, depth, metadata.

## `ThoughtGraph`

Grafo aciclico dirigido (DAG) de pensamientos.

### `add\_thought(thought: Thought) -> None`

Agrega un nodo al grafo.

**Parámetros:**

- `thought`: Pensamiento a insertar.

**Lanza:**

- `ValueError`: Si el id ya existe en el grafo.

### `get\_children(thought\_id: str) -> list[Thought]`

Retorna los hijos directos de un nodo.

**Parámetros:**

- `thought\_id`: ID del nodo padre.

**Retorna:** Lista de Thoughts hijos ordenada por score descendente.

### `get\_parent(thought\_id: str) -> Thought \| None`

Retorna el padre de un nodo.

**Parámetros:**

- `thought\_id`: ID del nodo hijo.

**Retorna:** Thought padre o None si es raiz o no existe.

### `get\_path\_to\_root(thought\_id: str) -> list[Thought]`

Obtiene el camino desde la raiz hasta el nodo dado.

**Parámetros:**

- `thought\_id`: ID del nodo destino.

**Retorna:** Lista ordenada [raiz, ..., nodo\_destino].

### `get\_leaves() -> list[Thought]`

Retorna todos los nodos hoja (sin hijos).

**Retorna:** Lista de Thoughts hoja ordenada por score descendente.

### `max\_depth() -> int`

Retorna la profundidad maxima del grafo.

**Retorna:** Profundidad maxima (0 si esta vacio).

### `node\_count() -> int`

Retorna el numero total de nodos.

**Retorna:** Cantidad de nodos.

### `to\_dict() -> dict[str, Any]`

Serializa el grafo completo a diccionario.

**Retorna:** Dict con root\_id, thoughts, edges, metrics.
