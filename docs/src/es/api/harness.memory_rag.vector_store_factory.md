<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.vector_store_factory`

Factory de vector stores: punto unico de construccion (ports & adapters).

### `get\_vector\_store(backend: str \| None = None, db\_path: str \| None = None, allow\_fallback: bool = False, config: Any = None) -> VectorStorePort`

Devuelve un adaptador de memoria que cumple ``VectorStorePort``.
