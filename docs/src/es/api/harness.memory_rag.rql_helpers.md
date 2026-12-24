<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.rql_helpers`

Helpers de RQL avanzado (Spec ruscadb-rql-advanced).

### `cte\_sql(cte\_name: str, cte\_query: str, main\_query: str) -> str`

Genera RQL con CTE (``WITH``).

**Parámetros:**

- `cte\_name`: Nombre del CTE (identificador validado).
- `cte\_query`: Subconsulta del CTE (RQL del caller).
- `main\_query`: Consulta principal (RQL del caller).

**Retorna:** RQL con la clausula ``WITH``.

### `union\_sql(q1: str, q2: str) -> str`

Genera RQL ``UNION``.

**Parámetros:**

- `q1`: Primera consulta RQL.
- `q2`: Segunda consulta RQL.

**Retorna:** RQL con ``UNION``.

### `intersect\_sql(q1: str, q2: str) -> str`

Genera RQL ``INTERSECT``.

**Parámetros:**

- `q1`: Primera consulta RQL.
- `q2`: Segunda consulta RQL.

**Retorna:** RQL con ``INTERSECT``.

### `window\_sql(collection: str, func: str, partition\_by: str \| None = None, order\_by: str = 'created\_at') -> str`

Genera RQL con window function.

**Parámetros:**

- `collection`: Coleccion destino (identificador validado).
- `func`: Funcion de ventana permitida (``ROW\_NUMBER()``...).
- `partition\_by`: Columna de particion opcional.
- `order\_by`: Columna de orden (identificador validado).

**Retorna:** RQL con ``OVER (...)``.
