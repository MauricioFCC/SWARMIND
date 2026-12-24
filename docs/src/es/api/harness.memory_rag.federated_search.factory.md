<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.federated_search.factory`

Factory de alto nivel (extraccion mecanica).

### `create\_federated\_search(backends: dict[str, VectorStoreAdapter] \| None = None, mmr\_lambda: float = DEFAULT\_MMR\_LAMBDA, cache\_max\_size: int = DEFAULT\_CACHE\_MAX\_SIZE, cache\_ttl: float = DEFAULT\_CACHE\_TTL\_SEC) -> FederatedVectorSearch`

Crea un FederatedVectorSearch con configuracion simplificada.
