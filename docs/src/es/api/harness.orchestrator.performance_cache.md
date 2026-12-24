<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.performance_cache`

PerformanceCache — Cache predictivo para respuestas de agentes.

## `PerformanceCache`

Caché LRU con TTL para respuestas de agentes.

### `get(key: str) -> Any \| None`

Recupera un valor del caché si existe y no ha expirado.

**Parámetros:**

- `key`: Clave a buscar en el caché.

**Retorna:** El valor asociado a la clave si existe y es vigente,

**Retorna:** None en caso contrario.

### `set(key: str, value: Any) -> None`

Almacena un valor en el caché.

**Parámetros:**

- `key`: Clave bajo la cual almacenar el valor.
- `value`: Valor a almacenar.

### `clear() -> None`

Limpia todas las entradas del caché y resetea estadísticas.

### `invalidate(key: str) -> bool`

Invalida una entrada específica del caché.

**Parámetros:**

- `key`: Clave a invalidar.

**Retorna:** True si la clave existía y fue eliminada, False en caso contrario.
