<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.hybrid_retriever`

hybrid\_retriever.py — RAG hibrido: fusion RRF de vector denso + BM25 disperso.

## `HybridResult`

Resultado fusionado de la busqueda hibrida.

## `HybridRetriever`

Retriever hibrido que fusiona vector denso y BM25 disperso con RRF.

### `retrieve(query: str, top\_k: int = 5, rerank: bool = False) -> list[HybridResult]`

Recupera documentos fusionando rankings denso y disperso (RRF).

**Parámetros:**

- `query`: Consulta del usuario.
- `top\_k`: Maximo de resultados fusionados a devolver.
- `rerank`: Si True, reordena la cola del ranking con MaxSim de ColBERT
(Spec ruscadb-colbert-rerank, stage 2).

**Retorna:** Lista de HybridResult ordenada por score descendente.

**Lanza:**

- `ValueError`: Si top\_k no es positivo o la query es vacia.

### `aretrieve(query: str, top\_k: int = 5, rerank: bool = False) -> list[HybridResult]`

Version asincrona de :meth:`retrieve` (Spec ruscadb-async-io).

**Parámetros:**

- `query`: Consulta del usuario.
- `top\_k`: Maximo de resultados fusionados a devolver.
- `rerank`: Reordena con MaxSim de ColBERT (ver :meth:`retrieve`).

**Retorna:** Lista de HybridResult ordenada por score descendente.

**Lanza:**

- `ValueError`: Si top\_k no es positivo o la query es vacia.
