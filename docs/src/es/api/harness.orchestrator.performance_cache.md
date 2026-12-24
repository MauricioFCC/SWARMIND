<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.performance_cache`

PerformanceCache — Cache predictivo para respuestas de agentes.

## `PerformanceCache`

Caché LRU con TTL para respuestas de agentes.

### `get(key: str) -> Any \| None`

Recupera un valor del caché si existe y no ha expirado.

### `set(key: str, value: Any) -> None`

Almacena un valor en el caché.

### `clear() -> None`

Limpia todas las entradas del caché y resetea estadísticas.

### `invalidate(key: str) -> bool`

Invalida una entrada específica del caché.
