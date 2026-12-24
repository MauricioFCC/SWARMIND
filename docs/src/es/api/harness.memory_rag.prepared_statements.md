<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.prepared_statements`

Cache de prepared statements para RuscaDB (Spec ruscadb-prepared-statements).

## `PreparedStatementCache`

Cache de statements parseados por hash de SQL.

### `key(sql: str) -> str`

Clave canonica para un SQL.

### `get(sql: str) -> str \| None`

Devuelve el SQL canonico cacheado o None.

### `put(sql: str) -> str`

Registra un SQL y devuelve su clave.

### `has(sql: str) -> bool`

_Sin docstring._

### `clear() -> None`

_Sin docstring._

### `stats() -> dict[str, int]`

_Sin docstring._
