<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.ruscadb_operations`

Operaciones operacionales y DDL del C-ABI de RuscaDB.

### `create\_index(handle: c\_void\_p, table: str, column: str) -> None`

Crea un indice secundario sobre ``table.column``.

### `alter\_table\_add\_column(handle: c\_void\_p, table: str, column: str, type\_code: int = 2) -> None`

Agrega una columna a una tabla existente (ALTER TABLE ADD COLUMN).

### `last\_affected() -> int`

Devuelve las filas afectadas por el ultimo update/delete.

### `last\_lsn(handle: c\_void\_p) -> int`

Devuelve el LSN del ultimo commit confirmado.

### `integrity\_check(handle: c\_void\_p) -> dict[str, Any]`

Ejecuta la verificacion de integridad del motor.

### `backup(handle: c\_void\_p, destination: str \| os.PathLike[str]) -> int`

Crea un backup online de la base en ``destination``.

### `explain(handle: c\_void\_p, sql: str) -> list[str]`

Devuelve el plan de ejecucion de una consulta RQL.

### `execute\_at(handle: c\_void\_p, sql: str, snapshot\_tx\_id: int = 0) -> list[Any]`

Ejecuta una consulta en un snapshot historico (time travel, SPEC-0129).

### `open\_encrypted(data\_path: str \| os.PathLike[str], passphrase: str, pool\_capacity: int = 8) -> c\_void\_p`

Abre (o crea) una base cifrada con passphrase (Argon2id).
