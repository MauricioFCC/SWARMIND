<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.async_ruscadb`

Wrapper async sobre RuscaDBStore (Spec ruscadb-async-io).

## `AsyncRuscaDBStore`

Wrapper async que delega en un store sincrono.

### `from\_path(db\_path: str \| None = None, write\_actor: bool = False, \*\*kwargs: Any) -> AsyncRuscaDBStore`

Construye el store RuscaDB y lo envuelve en async.

**Parámetros:**

- `db\_path`: Ruta de la base (``None`` usa el default de MemoryConfig).
- `write\_actor`: Activa el actor de escritura.
- `\*\*kwargs`: Argumentos extra para ``RuscaDBStore`` (p. ej. ``readonly``).

**Retorna:** Instancia async lista para usarse.

### `search(collection: str, query\_vector: Any, top\_k: int = 5, \*\*kwargs: Any) -> list[dict[str, Any]]`

Busqueda densa asincrona (KNN).

### `search\_binary(collection: str, query\_vector: Any, top\_k: int = 10, oversample: int \| None = None, \*\*kwargs: Any) -> list[dict[str, Any]]`

KNN binario asincrono (1 bit + rescore exacto).

### `search\_quantized(collection: str, query\_vector: Any, top\_k: int = 10) -> list[dict[str, Any]]`

KNN cuantizado asincrono (RaBitQ dos etapas).

### `search\_filtered(collection: str, query\_vector: Any, allowed\_ids: list[str], top\_k: int = 10) -> list[dict[str, Any]]`

KNN filtrado asincrono (ACORN) restringido a ids permitidos.

### `search\_adaptive(collection: str, query\_vector: Any, top\_k: int = 10, \*\*kwargs: Any) -> list[dict[str, Any]]`

Busqueda adaptativa asincrona (estrategia explicita del caller).

### `hybrid\_search(collection: str, query\_vector: Any, query\_text: str = '', top\_k: int = 5, \*\*kwargs: Any) -> list[dict[str, Any]]`

Busqueda hibrida asincrona (KNN + BM25 con RRF).

### `insert(collection: str, vectors: Any, metadata: list[dict[str, Any]], \*\*kwargs: Any) -> list[str]`

Inserta vectores + metadata (batcher > actor > hilo).

### `record\_access(collection: str, ids: list[str], now: str \| None = None) -> int`

Marca uso de registros (refuerzo por recencia).

### `full\_text\_search(collection: str, query: str, top\_k: int = 10, \*\*kwargs: Any) -> list[dict[str, Any]]`

Busqueda lexical asincrona (BM25).

### `delete(collection: str, ids: list[str]) -> int`

Elimina registros por id.

### `execute(sql: str) -> Any`

Ejecuta RQL de forma asincrona.

### `close() -> None`

Flushea lotes, cierra el actor y el store subyacente.
