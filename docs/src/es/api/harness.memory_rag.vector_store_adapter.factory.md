<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.vector_store_adapter.factory`

Factory de adaptadores para el paquete ``vector\_store\_adapter``.

### `create\_vector\_store(backend: str = 'lancedb', \*\*kwargs: Any) -> VectorStoreAdapter`

Factory method para crear instancias de adaptadores vectoriales.

**Parámetros:**

- `backend`: Nombre del backend ('lancedb', 'chroma', 'qdrant').
- `\*\*kwargs`: Argumentos especificos del adaptador (ej: db\_path, host, port).

**Retorna:** Instancia de VectorStoreAdapter configurada.

**Lanza:**

- `ValueError`: Si el backend no es soportado.
