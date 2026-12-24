<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.reflection_memory`

Memoria episodica de reflexiones (Reflexion, arXiv:2303.11366).

## `ReflectionMemory`

Memoria episodica de reflexiones sobre RuscaDB.

### `store(reflection: str, context: dict[str, Any] \| None = None) -> str`

Persiste una reflexion.

**Parámetros:**

- `reflection`: Texto de la reflexion.
- `context`: Metadata adicional (task\_id, score, etc.).

**Retorna:** Id logico del registro (cadena vacia si fallo).

### `retrieve(query: str, top\_k: int = 5) -> list[dict[str, Any]]`

Recupera reflexiones relevantes via FTS.

**Parámetros:**

- `query`: Consulta.
- `top\_k`: Numero de resultados.

**Retorna:** Lista de registros con metadata.

### `compact\_context(query: str, top\_k: int = 5) -> str`

Genera contexto compacto con las reflexiones relevantes.

**Parámetros:**

- `query`: Consulta.
- `top\_k`: Numero de reflexiones.

**Retorna:** Texto compacto (una linea por reflexion).
