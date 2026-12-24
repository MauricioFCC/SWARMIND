<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.sqlite_vec_adapter.core`

Clase principal ``SQLiteVecAdapter``.

## `SQLiteVecAdapter(\_CollectionOpsMixin, \_VectorOpsMixin)`

Adaptador vectorial portable con backend sqlite-vec o fallback Python puro.

### `initialize() -> None`

Inicializa la conexion SQLite y schema interno.

### `close() -> None`

Cierra la conexion SQLite de forma segura.
