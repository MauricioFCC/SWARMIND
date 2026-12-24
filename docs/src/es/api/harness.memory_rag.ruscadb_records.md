<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.ruscadb_records`

CRUD MVCC y blob store sobre el C-ABI de RuscaDB.

### `update\_record(handle: c\_void\_p, table: str, rid: str, scalars: dict[str, Any]) -> int`

Actualiza columnas de una fila por su ``RecordId`` (ULID).

### `delete\_record(handle: c\_void\_p, table: str, rid: str) -> int`

Borra logicamente (MVCC) una fila por su ``RecordId``.

### `get\_record(handle: c\_void\_p, table: str, rid: str) -> dict[str, Any] \| None`

Devuelve el registro completo (escalares, doc, aristas, vector).

### `put\_blob(handle: c\_void\_p, data: bytes) -> str`

Almacena un blob content-addressed y devuelve su hash SHA-256.

### `blob\_len(handle: c\_void\_p, blob\_hash: str) -> int`

Devuelve la longitud en bytes de un blob.

### `get\_blob(handle: c\_void\_p, blob\_hash: str) -> bytes`

Lee el contenido binario de un blob.

### `gc\_blobs(handle: c\_void\_p) -> int`

Purga blobs sin referencias vivas.
