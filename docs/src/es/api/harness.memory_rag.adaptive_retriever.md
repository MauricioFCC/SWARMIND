<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.adaptive_retriever`

Adaptive retrieval (frontier: arXiv:2403.14403) sobre RuscaDB/SWARMIND.

### `classify\_complexity(query: str) -> str`

Clasifica la complejidad de una consulta: 'simple', 'medium', 'complex'.

## `AdaptiveRetriever`

Retriever adaptativo que selecciona estrategia segun complejidad.

### `from\_store(store: Any, collection: str = 'memory', embed\_fn: Any = None) -> AdaptiveRetriever`

Construye un AdaptiveRetriever sobre un store RuscaDB/Lance.

### `retrieve(query: str, top\_k: int = 5) -> list[HybridResult]`

_Sin docstring._
