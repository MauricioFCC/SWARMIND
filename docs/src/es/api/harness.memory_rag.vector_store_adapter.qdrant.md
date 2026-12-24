<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.vector_store_adapter.qdrant`

Adaptador Qdrant para el paquete ``vector\_store\_adapter``.

## `QdrantAdapter(VectorStoreAdapter)`

Adaptador para Qdrant (produccion, alto rendimiento).

### `create\_collection(name: str, dimension: int = 384) -> None`

Crea una coleccion Qdrant con configuracion de vectores.

**Parámetros:**

- `name`: Nombre de la coleccion.
- `dimension`: Dimension del embedding.

**Lanza:**

- `RuntimeError`: Si la coleccion no puede crearse.

### `add(collection: str, vectors: list[list[float]], payloads: list[dict[str, Any]], ids: list[str] \| None = None) -> list[str]`

Agrega puntos (vectores + payload) a una coleccion Qdrant.

**Parámetros:**

- `collection`: Nombre de la coleccion.
- `vectors`: Vectores a insertar.
- `payloads`: Payload (metadatos) asociados.
- `ids`: IDs opcionales; si no se proveen se generan UUIDs.

**Retorna:** Lista de IDs asignados.

### `search(collection: str, vector: list[float], top\_k: int = 5, filters: dict[str, Any] \| None = None) -> list[SearchResult]`

Busqueda vectorial en Qdrant con filtro nativo.

**Parámetros:**

- `collection`: Nombre de la coleccion.
- `vector`: Vector de consulta.
- `top\_k`: Maximo de resultados.
- `filters`: Filtros Qdrant-style (dict campo -> valor).

**Retorna:** Lista de SearchResult.

### `delete(collection: str, ids: list[str]) -> None`

Elimina puntos por ID en Qdrant.

**Parámetros:**

- `collection`: Nombre de la coleccion.
- `ids`: IDs a eliminar (como string o integer).

### `list\_collections() -> list[str]`

Lista las colecciones disponibles en Qdrant.

**Retorna:** Lista de nombres de coleccion.
