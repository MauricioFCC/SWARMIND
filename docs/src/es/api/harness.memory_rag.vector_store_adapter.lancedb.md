<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.vector_store_adapter.lancedb`

Adaptador LanceDB para el paquete ``vector\_store\_adapter``.

## `LanceDBAdapter(VectorStoreAdapter)`

Adaptador para LanceDB (actual en produccion).

### `create\_collection(name: str, dimension: int = 384) -> None`

Crea una tabla LanceDB con un vector de ejemplo para definir el schema.

**Parámetros:**

- `name`: Nombre de la tabla/coleccion.
- `dimension`: Dimension del embedding.

**Lanza:**

- `RuntimeError`: Si la tabla no puede crearse.

### `add(collection: str, vectors: list[list[float]], payloads: list[dict[str, Any]], ids: list[str] \| None = None) -> list[str]`

Agrega registros a una tabla LanceDB.

**Parámetros:**

- `collection`: Nombre de la tabla.
- `vectors`: Vectores a insertar.
- `payloads`: Metadatos asociados.
- `ids`: IDs opcionales. Si no se proveen, se usa hash del payload.

**Retorna:** IDs asignados a los registros insertados.

### `search(collection: str, vector: list[float], top\_k: int = 5, filters: dict[str, Any] \| None = None) -> list[SearchResult]`

Busqueda vectorial en tabla LanceDB con post-filtro opcional.

**Parámetros:**

- `collection`: Nombre de la tabla.
- `vector`: Vector de consulta.
- `top\_k`: Maximo de resultados.
- `filters`: Filtros de metadatos (post-filtrado).

**Retorna:** Lista de SearchResult ordenados por distancia ascendente.

### `delete(collection: str, ids: list[str]) -> None`

Elimina registros por ID en una tabla LanceDB.

**Parámetros:**

- `collection`: Nombre de la tabla.
- `ids`: IDs a eliminar.

**Lanza:**

- `RuntimeError`: Si falla la eliminacion.

### `list\_collections() -> list[str]`

Lista las tablas disponibles en la base LanceDB.

**Retorna:** Lista de nombres de tabla.
