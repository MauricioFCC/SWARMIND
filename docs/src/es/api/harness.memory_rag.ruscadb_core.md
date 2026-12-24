<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.ruscadb_core`

Operaciones base del C-ABI de RuscaDB: apertura, paginas y RQL.

### `open(data\_path: str \| os.PathLike[str], pool\_capacity: int = 8) -> c\_void\_p`

Abre (o crea) una base RuscaDB.

### `read\_page(handle: c\_void\_p, page\_id: int) -> bytes`

Lee una pagina completa (``PAGE\_SIZE`` bytes).

### `write\_page(handle: c\_void\_p, page\_id: int, data: bytes) -> None`

Escribe una pagina completa (``PAGE\_SIZE`` bytes).

### `commit(handle: c\_void\_p) -> None`

Confirma los cambios pendientes (WAL-first + fsync).

### `close(handle: c\_void\_p) -> None`

Cierra el handle y libera el motor.

### `execute(handle: c\_void\_p, sql: str) -> str`

Ejecuta una consulta RQL y devuelve el JSON de las filas.

### `create\_table(handle: c\_void\_p, name: str, columns: Any) -> None`

Crea una tabla con el esquema JSON ``columns``.

### `insert\_record(handle: c\_void\_p, table: str, record: Any) -> None`

Inserta un registro JSON en ``table``.

### `list\_tables(handle: c\_void\_p) -> list[str]`

Lista los nombres de tablas de la base.

### `last\_inserted\_id() -> str`

Devuelve el ULID del ultimo registro insertado en este hilo.

### `open\_with\_options(data\_path: str \| os.PathLike[str], pool\_capacity: int = 8, blob\_path: str \| os.PathLike[str] \| None = None, readonly: bool = False) -> c\_void\_p`

Abre una base con blob store opcional y modo solo lectura.
