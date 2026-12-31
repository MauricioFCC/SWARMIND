<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.graph_rag_retriever`

GraphRAG de doble nivel sobre el grafo y FTS de RuscaDB.

## `GraphRAGRetriever`

Recuperador de doble nivel (local BM25 + expansion por grafo).

### `retrieve(query: str, top\_k: int = 5) -> list[dict[str, Any]]`

Recupera documentos fusionando nivel local y expansion de grafo.

**Parámetros:**

- `query`: Consulta en lenguaje natural.
- `top\_k`: Numero maximo de resultados.

**Retorna:** Lista de ``{id, text, metadata, score, local\_rank, graph\_rank}``

**Retorna:** ordenada por score RRF descendente. Los documentos solo locales

**Retorna:** tienen ``graph\_rank = 0`` y viceversa.
