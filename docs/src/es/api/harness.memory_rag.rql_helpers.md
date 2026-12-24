<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.rql_helpers`

Helpers de RQL avanzado (Spec ruscadb-rql-advanced).

### `cte\_sql(cte\_name: str, cte\_query: str, main\_query: str) -> str`

Genera RQL con CTE (``WITH``).

### `union\_sql(q1: str, q2: str) -> str`

Genera RQL ``UNION``.

### `intersect\_sql(q1: str, q2: str) -> str`

Genera RQL ``INTERSECT``.

### `window\_sql(collection: str, func: str, partition\_by: str \| None = None, order\_by: str = 'created\_at') -> str`

Genera RQL con window function.
