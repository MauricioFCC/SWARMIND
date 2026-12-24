<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.ruscadb_records`

CRUD MVCC y blob store sobre el C-ABI de RuscaDB.

### `update\_record(handle: c\_void\_p, table: str, rid: str, scalars: dict[str, Any]) -> int`

Actualiza columnas de una fila por su ``RecordId`` (ULID).

**Parámetros:**

- `handle`: Handle devuelto por :func:`open`.
- `table`: Tabla destino.
- `rid`: ULID del registro.
- `scalars`: Columnas nuevas (parciales).

**Retorna:** 1 si actualizo, 0 si la fila no existia.

**Lanza:**

- `RuscadbError`: si la DLL no lo soporta o el motor falla.

### `delete\_record(handle: c\_void\_p, table: str, rid: str) -> int`

Borra logicamente (MVCC) una fila por su ``RecordId``.

**Parámetros:**

- `handle`: Handle devuelto por :func:`open`.
- `table`: Tabla destino.
- `rid`: ULID del registro.

**Retorna:** 1 si borro, 0 si no existia.

**Lanza:**

- `RuscadbError`: si la DLL no lo soporta o el motor falla.

### `get\_record(handle: c\_void\_p, table: str, rid: str) -> dict[str, Any] \| None`

Devuelve el registro completo (escalares, doc, aristas, vector).

**Parámetros:**

- `handle`: Handle devuelto por :func:`open`.
- `table`: Tabla destino.
- `rid`: ULID del registro.

**Retorna:** El registro como dict, o None si no existe.

**Lanza:**

- `RuscadbError`: si la DLL no lo soporta o el motor falla.

### `put\_blob(handle: c\_void\_p, data: bytes) -> str`

Almacena un blob content-addressed y devuelve su hash SHA-256.

**Parámetros:**

- `handle`: Handle abierto con ``blob\_path``.
- `data`: Contenido binario.

**Retorna:** El hash hexadecimal del blob.

**Lanza:**

- `RuscadbError`: si la DLL no lo soporta o el motor falla.

### `blob\_len(handle: c\_void\_p, blob\_hash: str) -> int`

Devuelve la longitud en bytes de un blob.

**Parámetros:**

- `handle`: Handle abierto con ``blob\_path``.
- `blob\_hash`: Hash devuelto por :func:`put\_blob`.

**Retorna:** Longitud en bytes (0 si no existe).

### `get\_blob(handle: c\_void\_p, blob\_hash: str) -> bytes`

Lee el contenido binario de un blob.

**Parámetros:**

- `handle`: Handle abierto con ``blob\_path``.
- `blob\_hash`: Hash devuelto por :func:`put\_blob`.

**Retorna:** Los bytes del blob (vacio si no existe).

**Lanza:**

- `RuscadbError`: si la DLL no lo soporta o la lectura falla.

### `gc\_blobs(handle: c\_void\_p) -> int`

Purga blobs sin referencias vivas.

**Parámetros:**

- `handle`: Handle abierto con ``blob\_path``.

**Retorna:** Numero de blobs eliminados.
