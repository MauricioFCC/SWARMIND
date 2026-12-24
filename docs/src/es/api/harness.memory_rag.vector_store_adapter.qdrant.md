<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.vector_store_adapter.qdrant`

Adaptador Qdrant para el paquete ``vector\_store\_adapter``.

## `QdrantAdapter(VectorStoreAdapter)`

Adaptador para Qdrant (produccion, alto rendimiento).

### `create\_collection(name: str, dimension: int = 384) -> None`

Crea una coleccion Qdrant con configuracion de vectores.

### `add(collection: str, vectors: list[list[float]], payloads: list[dict[str, Any]], ids: list[str] \| None = None) -> list[str]`

Agrega puntos (vectores + payload) a una coleccion Qdrant.

### `search(collection: str, vector: list[float], top\_k: int = 5, filters: dict[str, Any] \| None = None) -> list[SearchResult]`

Busqueda vectorial en Qdrant con filtro nativo.

### `delete(collection: str, ids: list[str]) -> None`

Elimina puntos por ID en Qdrant.

### `list\_collections() -> list[str]`

Lista las colecciones disponibles en Qdrant.
