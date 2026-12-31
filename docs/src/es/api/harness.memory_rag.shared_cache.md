<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.shared_cache`

SharedSemanticCache — Cache semantico compartido entre agentes.

## `CacheEntry`

Entrada individual en el cache compartido.

## `CacheStats`

Estadisticas del cache compartido.

## `SharedSemanticCache`

Cache semantico compartido entre agentes con thread-safety.

### `get(text: str, agent\_id: str = '') -> str \| None`

Busca un resultado en cache por similitud semantica.

**Parámetros:**

- `text`: Texto de consulta.
- `agent\_id`: ID del agente que consulta (para metricas).

**Retorna:** Resultado cacheado o None si no hay match.

### `set(text: str, result: str, model: str, agent\_id: str = '') -> str`

Almacena un resultado en cache.

**Parámetros:**

- `text`: Texto de consulta.
- `result`: Resultado a cachear.
- `model`: Modelo que genero el resultado.
- `agent\_id`: ID del agente que almacena.

**Retorna:** Key de la entrada creada.

### `get\_stats() -> CacheStats`

Retorna estadisticas del cache.

**Retorna:** CacheStats con metricas actuales.

### `clear() -> int`

Limpia todo el cache.

**Retorna:** Numero de entradas eliminadas.
