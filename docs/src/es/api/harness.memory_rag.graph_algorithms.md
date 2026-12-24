<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.graph_algorithms`

Algoritmos de grafo para SWARMIND (Spec ruscadb-graph-algorithms).

### `pagerank(adj: dict[Any, list[Any]], damping: float = 0.85, iterations: int = 20) -> dict[Any, float]`

Calcula PageRank sobre un grafo dirigido.

### `betweenness\_centrality(adj: dict[Any, list[Any]]) -> dict[Any, float]`

Centralidad de intermediacion (Brandes).

### `shortest\_path(adj: dict[Any, list[Any]], source: Any, target: Any) -> list[Any]`

Camino mas corto (BFS) entre source y target.

### `connected\_components(adj: dict[Any, list[Any]]) -> list[set[Any]]`

Componentes conectados (grafo no dirigido).
