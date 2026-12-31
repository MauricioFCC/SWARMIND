<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.ruscadb_core`

Operaciones base del C-ABI de RuscaDB: apertura, paginas y RQL.

### `open(data\_path: str \| os.PathLike[str], pool\_capacity: int = 8) -> c\_void\_p`

Abre (o crea) una base RuscaDB.

**Parámetros:**

- `data\_path`: Ruta del archivo de paginas.
- `pool\_capacity`: Numero de marcos del buffer pool (>= 1).

**Retorna:** El handle opaco devuelto por el ABI.

**Lanza:**

- `RuscadbError`: si el ABI devuelve un error.

### `read\_page(handle: c\_void\_p, page\_id: int) -> bytes`

Lee una pagina completa (``PAGE\_SIZE`` bytes).

**Parámetros:**

- `handle`: Handle devuelto por :func:`open`.
- `page\_id`: Identificador de la pagina.

**Retorna:** El contenido de la pagina como ``bytes``.

**Lanza:**

- `RuscadbError`: si el ABI devuelve un error.

### `write\_page(handle: c\_void\_p, page\_id: int, data: bytes) -> None`

Escribe una pagina completa (``PAGE\_SIZE`` bytes).

**Parámetros:**

- `handle`: Handle devuelto por :func:`open`.
- `page\_id`: Identificador de la pagina.
- `data`: Contenido de exactamente ``PAGE\_SIZE`` bytes.

**Lanza:**

- `ValueError`: si ``data`` no mide ``PAGE\_SIZE`` bytes.
- `RuscadbError`: si el ABI devuelve un error.

### `commit(handle: c\_void\_p) -> None`

Confirma los cambios pendientes (WAL-first + fsync).

**Parámetros:**

- `handle`: Handle devuelto por :func:`open`.

**Lanza:**

- `RuscadbError`: si el ABI devuelve un error.

### `close(handle: c\_void\_p) -> None`

Cierra el handle y libera el motor.

**Parámetros:**

- `handle`: Handle devuelto por :func:`open`.

**Lanza:**

- `RuscadbError`: si el ABI devuelve un error.

### `execute(handle: c\_void\_p, sql: str) -> str`

Ejecuta una consulta RQL y devuelve el JSON de las filas.

**Parámetros:**

- `handle`: Handle devuelto por :func:`open`.
- `sql`: Consulta RQL en texto UTF-8.

**Retorna:** El JSON serializado de las filas.

**Lanza:**

- `RuscadbError`: si la consulta o el handle fallan.

### `create\_table(handle: c\_void\_p, name: str, columns: Any) -> None`

Crea una tabla con el esquema JSON ``columns``.

**Parámetros:**

- `handle`: Handle abierto.
- `name`: Nombre de la tabla.
- `columns`: Columnas del esquema serializables a JSON.

**Lanza:**

- `RuscadbError`: si el ABI devuelve un error.

### `insert\_record(handle: c\_void\_p, table: str, record: Any) -> None`

Inserta un registro JSON en ``table``.

**Parámetros:**

- `handle`: Handle abierto.
- `table`: Tabla destino.
- `record`: Registro serializable a JSON.

**Lanza:**

- `RuscadbError`: si el ABI devuelve un error.

### `list\_tables(handle: c\_void\_p) -> list[str]`

Lista los nombres de tablas de la base.

**Parámetros:**

- `handle`: Handle abierto.

**Retorna:** Lista de nombres de tabla.

**Lanza:**

- `RuscadbError`: si el ABI devuelve un error.

### `last\_inserted\_id() -> str`

Devuelve el ULID del ultimo registro insertado en este hilo.

### `open\_with\_options(data\_path: str \| os.PathLike[str], pool\_capacity: int = 8, blob\_path: str \| os.PathLike[str] \| None = None, readonly: bool = False) -> c\_void\_p`

Abre una base con blob store opcional y modo solo lectura.

**Parámetros:**

- `data\_path`: Ruta del archivo de paginas.
- `pool\_capacity`: Numero de marcos del buffer pool.
- `blob\_path`: Directorio del blob store, o None.
- `readonly`: Abre en modo solo lectura (lectores concurrentes).

**Retorna:** El handle opaco del ABI.

**Lanza:**

- `RuscadbError`: si el ABI devuelve un error.
