<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.vector_store_adapter.base`

Adaptador abstracto base para el paquete ``vector\_store\_adapter``.

## `VectorStoreAdapter(ABC)`

Interfaz abstracta para bases de datos vectoriales.

### `create\_collection(name: str, dimension: int = 384) -> None`

Crea una coleccion (tabla) en el vector store.

### `add(collection: str, vectors: list[list[float]], payloads: list[dict[str, Any]], ids: list[str] \| None = None) -> list[str]`

Agrega vectores con sus metadatos a una coleccion.

### `search(collection: str, vector: list[float], top\_k: int = 5, filters: dict[str, Any] \| None = None) -> list[SearchResult]`

Busqueda por similitud vectorial con filtros opcionales.

### `delete(collection: str, ids: list[str]) -> None`

Elimina registros por sus IDs.

### `list\_collections() -> list[str]`

Lista todas las colecciones disponibles.
