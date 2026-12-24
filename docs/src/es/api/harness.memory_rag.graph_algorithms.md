<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.graph_algorithms`

Algoritmos de grafo para SWARMIND (Spec ruscadb-graph-algorithms).

### `pagerank(adj: dict[Any, list[Any]], damping: float = 0.85, iterations: int = 20) -> dict[Any, float]`

Calcula PageRank sobre un grafo dirigido.

**Parámetros:**

- `adj`: Mapa nodo -> lista de vecinos salientes.
- `damping`: Factor de amortiguacion (default 0.85).
- `iterations`: Numero de iteraciones.

**Retorna:** Mapa nodo -> score PageRank (suma 1).

### `betweenness\_centrality(adj: dict[Any, list[Any]]) -> dict[Any, float]`

Centralidad de intermediacion (Brandes).

**Parámetros:**

- `adj`: Mapa nodo -> lista de vecinos salientes (tratado como no dirigido).

**Retorna:** Mapa nodo -> centralidad.

### `shortest\_path(adj: dict[Any, list[Any]], source: Any, target: Any) -> list[Any]`

Camino mas corto (BFS) entre source y target.

**Parámetros:**

- `adj`: Mapa nodo -> vecinos.
- `source`: Nodo origen.
- `target`: Nodo destino.

**Retorna:** Lista de nodos del camino (vacia si no hay camino).

### `connected\_components(adj: dict[Any, list[Any]]) -> list[set[Any]]`

Componentes conectados (grafo no dirigido).

**Parámetros:**

- `adj`: Mapa nodo -> vecinos.

**Retorna:** Lista de sets de nodos por componente.
