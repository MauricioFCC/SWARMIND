<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.vector_store_adapter.chroma`

Adaptador Chroma para el paquete ``vector\_store\_adapter``.

## `ChromaAdapter(VectorStoreAdapter)`

Adaptador para Chroma (serverless, alternativa ligera).

### `create\_collection(name: str, dimension: int = 384) -> None`

Crea una coleccion Chroma (si no existe, la crea).

**Parámetros:**

- `name`: Nombre de la coleccion.
- `dimension`: Dimension del embedding (ignorado en Chroma, se infiere).

**Lanza:**

- `RuntimeError`: Si la coleccion no puede crearse.

### `add(collection: str, vectors: list[list[float]], payloads: list[dict[str, Any]], ids: list[str] \| None = None) -> list[str]`

Agrega vectores con metadatos a una coleccion Chroma.

**Parámetros:**

- `collection`: Nombre de la coleccion.
- `vectors`: Vectores a insertar.
- `payloads`: Metadatos (chroma los llama metadatas).
- `ids`: IDs opcionales; si no se proveen se generan como str(i).

**Retorna:** Lista de IDs asignados.

### `search(collection: str, vector: list[float], top\_k: int = 5, filters: dict[str, Any] \| None = None) -> list[SearchResult]`

Busqueda vectorial en Chroma con filtro opcional (where).

**Parámetros:**

- `collection`: Nombre de la coleccion.
- `vector`: Vector de consulta.
- `top\_k`: Maximo de resultados.
- `filters`: Filtros where de Chroma.

**Retorna:** Lista de SearchResult.

### `delete(collection: str, ids: list[str]) -> None`

Elimina registros por ID en Chroma.

**Parámetros:**

- `collection`: Nombre de la coleccion.
- `ids`: IDs a eliminar.

### `list\_collections() -> list[str]`

Lista las colecciones disponibles en Chroma.

**Retorna:** Lista de nombres de coleccion.
