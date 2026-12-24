<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.lance_vector_store.core`

Clase principal ``LanceVectorStore``.

## `LanceVectorStore(\_LanceDBBackendMixin, \_LifecycleMixin)`

Unified vector store that wraps LanceDB.

### `create\_collection(name: str, schema: dict[str, str] \| None = None, dim: int \| None = None) -> None`

Create a new collection.

### `list\_collections() -> list[str]`

Return list of available collection names.

### `insert(collection: str, vectors: np.ndarray, metadata: list[dict[str, Any]]) -> list[str]`

Insert vectors with associated metadata into a collection.

### `update\_records(collection: str, filters: dict[str, Any], updates: dict[str, Any]) -> int`

Actualiza registros que coinciden con los filtros en una coleccion.

### `search(collection: str, query\_vector: np.ndarray, top\_k: int = 5, filters: dict[str, Any] \| None = None, \*\*kwargs: Any) -> list[dict[str, Any]]`

Vector similarity search with optional metadata filtering.

### `hybrid\_search(collection: str, query\_vector: np.ndarray, query\_text: str = '', top\_k: int = 5, \*\*kwargs: Any) -> list[dict[str, Any]]`

Hybrid search: similitud vectorial + re-ranking por keyword.

### `get\_collection\_stats(name: str) -> dict[str, Any]`

Return collection metadata: item\_count, schema, last\_updated.

### `from\_config(config: MemoryConfig \| None = None) -> LanceVectorStore`

Crea un LanceVectorStore desde un MemoryConfig.
