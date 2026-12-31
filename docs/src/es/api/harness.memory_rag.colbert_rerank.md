<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.colbert_rerank`

ColBERT-style reranking (MaxSim) para SWARMIND.

### `maxsim\_score(query: str, doc: str) -> float`

Score MaxSim simplificado: suma de max cosine por token de query.

**Parámetros:**

- `query`: Consulta.
- `doc`: Documento.

**Retorna:** Score (mayor = mas relevante).

### `rerank(query: str, candidates: list[dict[str, Any]], top\_k: int = 5) -> list[dict[str, Any]]`

Rerankea candidatos por MaxSim.

**Parámetros:**

- `query`: Consulta.
- `candidates`: Lista de dicts con 'text' o 'metadata'.
- `top\_k`: Numero de resultados.

**Retorna:** Lista rerankeada con campo 'rerank\_score'.
