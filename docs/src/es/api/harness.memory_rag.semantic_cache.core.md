<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.semantic_cache.core`

Clase principal ``SemanticCache``.

## `SemanticCache(\_SemanticCacheOpsMixin, \_SemanticCacheCoreHelpersMixin)`

Cache semantico de respuestas LLM usando LanceDB.

### `get(prompt: str, agent\_role: str = '\*', threshold: float \| None = None) -> str \| None`

Buscar respuesta cacheada para un prompt.

**Retorna:** La respuesta cacheada o None si no hay match.

### `set(prompt: str, response: str, agent\_role: str = '\*', ttl\_seconds: int \| None = None, metadata: dict[str, Any] \| None = None) -> bool`

Almacenar respuesta en cache.

**Parámetros:**

- `prompt`: El prompt original.
- `response`: La respuesta del LLM.
- `agent\_role`: Rol del agente que genero la respuesta.
- `ttl\_seconds`: TTL personalizado (usa default si None).
- `metadata`: Metadatos adicionales.

### `get\_stats() -> dict[str, Any]`

Return cache statistics.

### `clear() -> int`

Limpiar todas las entradas del cache.

**Retorna:** Numero de entradas eliminadas.

### `record\_feedback(prompt: str, correct: bool) -> float`

Registra si un hit fue correcto y ajusta el umbral (vCache).

**Parámetros:**

- `prompt`: Prompt que produjo el hit.
- `correct`: True si la respuesta cacheada fue correcta.

**Retorna:** Umbral aprendido para esa familia de prompt.

**Lanza:**

- `RuntimeError`: Si el umbral adaptativo no esta activo.

### `invalidate\_version(version: str \| None = None) -> int`

Invalida en bloque las entradas de otra version de dataset.

**Parámetros:**

- `version`: Version objetivo; ``None`` usa ``self.\_dataset\_version``.

**Retorna:** Numero de entradas eliminadas.

### `clear\_expired() -> int`

Elimina entradas expiradas del cache.

**Retorna:** Numero de entradas eliminadas.
