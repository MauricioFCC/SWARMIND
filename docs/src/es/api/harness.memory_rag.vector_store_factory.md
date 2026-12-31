<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.vector_store_factory`

Factory de vector stores: punto unico de construccion (ports & adapters).

### `get\_vector\_store(backend: str \| None = None, db\_path: str \| None = None, allow\_fallback: bool = False, config: Any = None) -> VectorStorePort`

Devuelve un adaptador de memoria que cumple ``VectorStorePort``.

**Parámetros:**

- `backend`: Backend pedido (``ruscadb`` o ``memory``).
- `db\_path`: Ruta de la base; None usa el default del adaptador.
- `allow\_fallback`: Permite degradar a in-memory.
- `config`: MemoryConfig opcional.

**Retorna:** Adaptador que implementa ``VectorStorePort``.

**Lanza:**

- `ValueError`: Si el backend no esta soportado o esta retirado.
- `TypeError`: Si el adaptador construido no cumple el puerto.
