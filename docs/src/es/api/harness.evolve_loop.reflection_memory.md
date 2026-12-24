<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.reflection_memory`

Memoria episodica de reflexiones (Reflexion, arXiv:2303.11366).

## `ReflectionMemory`

Memoria episodica de reflexiones sobre RuscaDB.

### `store(reflection: str, context: dict[str, Any] \| None = None) -> str`

Persiste una reflexion.

### `retrieve(query: str, top\_k: int = 5) -> list[dict[str, Any]]`

Recupera reflexiones relevantes via FTS.

### `compact\_context(query: str, top\_k: int = 5) -> str`

Genera contexto compacto con las reflexiones relevantes.
