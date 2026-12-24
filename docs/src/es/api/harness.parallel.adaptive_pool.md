<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.parallel.adaptive_pool`

AdaptivePool — Worker pool con auto-escalado por carga del sistema.

## `PoolMetrics`

Metricas de operacion del AdaptivePool.

## `AdaptivePool`

Pool de workers con auto-escalado por carga del sistema.

### `submit(fn: Callable, \*args: Any, \*\*kwargs: Any) -> Future`

Envía una tarea al pool.

**Parámetros:**

- `fn`: Funcion a ejecutar.
- `args`: Argumentos posicionales.
- `kwargs`: Argumentos nominales.

**Retorna:** Future para obtener el resultado.

**Lanza:**

- `RuntimeError`: Si el pool esta cerrado.

### `get\_metrics() -> PoolMetrics`

Retorna metricas actuales del pool.

**Retorna:** PoolMetrics con el estado actual.

### `shutdown(wait: bool = True) -> None`

Cierra el pool y libera recursos.

**Parámetros:**

- `wait`: Esperar a que las tareas pendientes terminen.
