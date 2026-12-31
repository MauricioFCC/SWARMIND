<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.vector_store_adapter.base`

Adaptador abstracto base para el paquete ``vector\_store\_adapter``.

## `VectorStoreAdapter(ABC)`

Interfaz abstracta para bases de datos vectoriales.

### `create\_collection(name: str, dimension: int = 384) -> None`

Crea una coleccion (tabla) en el vector store.

**Parámetros:**

- `name`: Nombre de la coleccion.
- `dimension`: Dimensionalidad del embedding (default: 384).

**Lanza:**

- `RuntimeError`: Si la coleccion no puede crearse.

### `add(collection: str, vectors: list[list[float]], payloads: list[dict[str, Any]], ids: list[str] \| None = None) -> list[str]`

Agrega vectores con sus metadatos a una coleccion.

**Parámetros:**

- `collection`: Nombre de la coleccion destino.
- `vectors`: Lista de vectores (cada uno es List[float]).
- `payloads`: Lista de diccionarios con metadatos, uno por vector.
- `ids`: IDs opcionales. Si no se proveen, se generan automaticamente.

**Retorna:** Lista de IDs asignados a los registros insertados.

**Lanza:**

- `RuntimeError`: Si la coleccion no existe o falla la insercion.

### `search(collection: str, vector: list[float], top\_k: int = 5, filters: dict[str, Any] \| None = None) -> list[SearchResult]`

Busqueda por similitud vectorial con filtros opcionales.

**Parámetros:**

- `collection`: Nombre de la coleccion.
- `vector`: Vector de consulta.
- `top\_k`: Numero maximo de resultados (default: 5).
- `filters`: Filtros de metadatos (campo -> valor).

**Retorna:** Lista de SearchResult ordenados por score descendente.

**Lanza:**

- `RuntimeError`: Si la coleccion no existe.

### `delete(collection: str, ids: list[str]) -> None`

Elimina registros por sus IDs.

**Parámetros:**

- `collection`: Nombre de la coleccion.
- `ids`: Lista de IDs a eliminar.

**Lanza:**

- `RuntimeError`: Si la coleccion no existe o falla la eliminacion.

### `list\_collections() -> list[str]`

Lista todas las colecciones disponibles.

**Retorna:** Lista de nombres de coleccion.
