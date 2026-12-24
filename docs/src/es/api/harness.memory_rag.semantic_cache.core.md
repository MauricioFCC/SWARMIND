<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.semantic_cache.core`

Clase principal ``SemanticCache``.

## `SemanticCache(\_SemanticCacheOpsMixin, \_SemanticCacheCoreHelpersMixin)`

Cache semantico de respuestas LLM usando LanceDB.

### `get(prompt: str, agent\_role: str = '\*', threshold: float \| None = None) -> str \| None`

Buscar respuesta cacheada para un prompt.

### `set(prompt: str, response: str, agent\_role: str = '\*', ttl\_seconds: int \| None = None, metadata: dict[str, Any] \| None = None) -> bool`

Almacenar respuesta en cache.

### `get\_stats() -> dict[str, Any]`

Return cache statistics.

### `clear() -> int`

Limpiar todas las entradas del cache.

### `record\_feedback(prompt: str, correct: bool) -> float`

Registra si un hit fue correcto y ajusta el umbral (vCache).

### `invalidate\_version(version: str \| None = None) -> int`

Invalida en bloque las entradas de otra version de dataset.

### `clear\_expired() -> int`

Elimina entradas expiradas del cache.
