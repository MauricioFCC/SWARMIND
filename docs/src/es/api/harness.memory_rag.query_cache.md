<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.query_cache`

Query result cache persistente (Spec ruscadb-query-cache).

## `QueryResultCache`

Cache de resultados de RQL con TTL e invalidacion por coleccion.

### `key(sql: str, params: tuple[Any, ...] = ()) -> str`

Genera la clave de cache para una query.

### `get(sql: str, params: tuple[Any, ...] = ()) -> Any \| None`

Devuelve el resultado cacheado o None si expiro/no existe.

**Parámetros:**

- `sql`: Consulta RQL usada como clave.
- `params`: Parametros que completan la clave.

**Retorna:** El valor cacheado vigente, o ``None`` en miss/expiracion.

### `set(sql: str, value: Any, params: tuple[Any, ...] = (), collection: str \| None = None) -> None`

Almacena un resultado en cache.

### `invalidate(collection: str) -> int`

Invalida todas las entradas de una coleccion. Devuelve cuantas.

### `clear() -> None`

Vacia toda la cache.

### `stats() -> dict[str, int]`

Estadisticas de uso de la cache.

**Retorna:** ``entries`` y ``collections`` vigentes, mas los contadores

**Retorna:** acumulados ``hits``/``misses``/``expired`` (``expired`` es un

**Retorna:** subconjunto de ``misses``).
