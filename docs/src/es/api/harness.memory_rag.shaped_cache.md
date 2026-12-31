<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.shaped_cache`

shaped\_cache — Cache con forma activa: LRU + TTL + relevancia.

## `ShapedCache`

Cache con forma activa: LRU + TTL + relevancia.

### `get\_shaped(prompt: str, threshold: float = DEFAULT\_SIMILARITY\_THRESHOLD, context\_window: int \| None = None) -> dict[str, Any] \| None`

Obtener respuesta del cache con forma activa.

**Parámetros:**

- `prompt`: Prompt del agente.
- `threshold`: Umbral de similitud semantica.
- `context\_window`: Ventana de contexto actual (para compactacion opcional).

**Retorna:** Respuesta cacheada o None.

### `set\_shaped(prompt: str, response: str, metadata: dict[str, Any] \| None = None, token\_cost: int = 0) -> str`

Almacenar respuesta en cache con forma activa.

**Parámetros:**

- `prompt`: Prompt original.
- `response`: Respuesta a cachear.
- `metadata`: Metadatos adicionales.
- `token\_cost`: Costo en tokens de esta entrada.

**Retorna:** Hash del prompt almacenado.

### `clear\_expired() -> int`

Limpiar entradas expiradas por TTL.

**Retorna:** Numero de entradas eliminadas.

### `get\_stats() -> dict[str, Any]`

Metricas de uso del cache con forma.

**Retorna:** Dict con: hit\_rate, lru\_size, max\_tokens, entradas\_expiradas.
