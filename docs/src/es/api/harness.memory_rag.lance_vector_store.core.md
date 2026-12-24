<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.lance_vector_store.core`

Clase principal ``LanceVectorStore``.

## `LanceVectorStore(\_LanceDBBackendMixin, \_LifecycleMixin)`

Unified vector store that wraps LanceDB.

### `create\_collection(name: str, schema: dict[str, str] \| None = None, dim: int \| None = None) -> None`

Create a new collection.

**Parámetros:**

- `name`: Collection name.
- `schema`: Optional dict of field\_name -> type\_string.
- `dim`: Dimension del embedding para la tabla LanceDB; por defecto
``\_embedding\_dim`` (384). Necesario si el modelo no es 384.

### `list\_collections() -> list[str]`

Return list of available collection names.

### `insert(collection: str, vectors: np.ndarray, metadata: list[dict[str, Any]]) -> list[str]`

Insert vectors with associated metadata into a collection.

**Parámetros:**

- `collection`: Target collection name.
- `vectors`: Matriz (n\_items, dim) o vector unico (lista o ndarray).
- `metadata`: List of dicts, one per vector.

**Retorna:** List of inserted record IDs.

### `update\_records(collection: str, filters: dict[str, Any], updates: dict[str, Any]) -> int`

Actualiza registros que coinciden con los filtros en una coleccion.

**Parámetros:**

- `collection`: Nombre de la coleccion.
- `filters`: Dict de campo -> valor para seleccionar registros.
- `updates`: Dict de campo -> valor con los cambios a aplicar.

**Retorna:** Numero de registros actualizados.

### `search(collection: str, query\_vector: np.ndarray, top\_k: int = 5, filters: dict[str, Any] \| None = None, \*\*kwargs: Any) -> list[dict[str, Any]]`

Vector similarity search with optional metadata filtering.

**Parámetros:**

- `collection`: Collection name.
- `query\_vector`: 1-D query embedding (lista o ndarray).
- `top\_k`: Number of results to return.
- `filters`: Optional dict of field -> value for pre-filtering.
- `\*\*kwargs`: Opciones de gobernanza aceptadas por el puerto
(``allow\_quarantined``/``min\_trust``/``half\_life\_days``);
LanceDB no las aplica (no hay trust tagging nativo).

**Retorna:** List of result dicts with keys: id, score, metadata, created\_at.

### `hybrid\_search(collection: str, query\_vector: np.ndarray, query\_text: str = '', top\_k: int = 5, \*\*kwargs: Any) -> list[dict[str, Any]]`

Hybrid search: similitud vectorial + re-ranking por keyword.

**Parámetros:**

- `collection`: Collection name.
- `query\_vector`: 1-D query embedding.
- `query\_text`: Keyword string to match against metadata fields.
- `top\_k`: Number of results to return.
- `\*\*kwargs`: ``keyword\_filter`` se acepta como alias historico.

**Retorna:** List of result dicts ordered by combined score.

### `get\_collection\_stats(name: str) -> dict[str, Any]`

Return collection metadata: item\_count, schema, last\_updated.

**Parámetros:**

- `name`: Collection name.

**Retorna:** Dict with keys: name, item\_count, schema, last\_updated.

### `from\_config(config: MemoryConfig \| None = None) -> LanceVectorStore`

Crea un LanceVectorStore desde un MemoryConfig.

**Parámetros:**

- `config`: MemoryConfig. Si es None, usa get\_memory\_config().

**Retorna:** LanceVectorStore configurado.
