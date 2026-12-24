<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.ruscadb_operations`

Operaciones operacionales y DDL del C-ABI de RuscaDB.

### `create\_index(handle: c\_void\_p, table: str, column: str) -> None`

Crea un indice secundario sobre ``table.column``.

**Parámetros:**

- `handle`: Handle devuelto por :func:`open`.
- `table`: Tabla destino.
- `column`: Columna a indexar.

**Lanza:**

- `RuscadbError`: si la DLL no lo soporta o el motor falla.

### `alter\_table\_add\_column(handle: c\_void\_p, table: str, column: str, type\_code: int = 2) -> None`

Agrega una columna a una tabla existente (ALTER TABLE ADD COLUMN).

**Parámetros:**

- `handle`: Handle abierto.
- `table`: Tabla a evolucionar.
- `column`: Columna nueva.
- `type\_code`: 0=INT, 1=FLOAT, 2=TEXT, 3=BOOL.

**Lanza:**

- `RuscadbError`: si la DLL no exporta ``ruscadb\_alter\_table`` o el motor
rechaza la evolucion.

### `last\_affected() -> int`

Devuelve las filas afectadas por el ultimo update/delete.

**Retorna:** Numero de filas (0 si no hubo cambios).

### `last\_lsn(handle: c\_void\_p) -> int`

Devuelve el LSN del ultimo commit confirmado.

### `integrity\_check(handle: c\_void\_p) -> dict[str, Any]`

Ejecuta la verificacion de integridad del motor.

**Parámetros:**

- `handle`: Handle abierto.

**Retorna:** Reporte con ``wal\_ok``, ``heap\_ok``, ``vector\_ok`` y ``details``.

### `backup(handle: c\_void\_p, destination: str \| os.PathLike[str]) -> int`

Crea un backup online de la base en ``destination``.

**Parámetros:**

- `handle`: Handle abierto.
- `destination`: Ruta destino del backup.

**Retorna:** Numero de archivos copiados.

### `explain(handle: c\_void\_p, sql: str) -> list[str]`

Devuelve el plan de ejecucion de una consulta RQL.

**Parámetros:**

- `handle`: Handle abierto.
- `sql`: Consulta RQL.

**Retorna:** Lineas del plan.

### `execute\_at(handle: c\_void\_p, sql: str, snapshot\_tx\_id: int = 0) -> list[Any]`

Ejecuta una consulta en un snapshot historico (time travel, SPEC-0129).

**Parámetros:**

- `handle`: Handle abierto.
- `sql`: Consulta RQL.
- `snapshot\_tx\_id`: TxId (LSN) del snapshot; 0 = snapshot actual.

**Retorna:** Filas visibles en ese snapshot.

### `open\_encrypted(data\_path: str \| os.PathLike[str], passphrase: str, pool\_capacity: int = 8) -> c\_void\_p`

Abre (o crea) una base cifrada con passphrase (Argon2id).

**Parámetros:**

- `data\_path`: Ruta del archivo de paginas.
- `passphrase`: Secreto del usuario.
- `pool\_capacity`: Numero de marcos del buffer pool.

**Retorna:** El handle opaco del ABI.
