<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.vector_store_adapter.chroma`

Adaptador Chroma para el paquete ``vector\_store\_adapter``.

## `ChromaAdapter(VectorStoreAdapter)`

Adaptador para Chroma (serverless, alternativa ligera).

### `create\_collection(name: str, dimension: int = 384) -> None`

Crea una coleccion Chroma (si no existe, la crea).

### `add(collection: str, vectors: list[list[float]], payloads: list[dict[str, Any]], ids: list[str] \| None = None) -> list[str]`

Agrega vectores con metadatos a una coleccion Chroma.

### `search(collection: str, vector: list[float], top\_k: int = 5, filters: dict[str, Any] \| None = None) -> list[SearchResult]`

Busqueda vectorial en Chroma con filtro opcional (where).

### `delete(collection: str, ids: list[str]) -> None`

Elimina registros por ID en Chroma.

### `list\_collections() -> list[str]`

Lista las colecciones disponibles en Chroma.
