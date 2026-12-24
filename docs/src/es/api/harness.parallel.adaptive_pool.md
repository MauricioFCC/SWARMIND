<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.parallel.adaptive_pool`

AdaptivePool — Worker pool con auto-escalado por carga del sistema.

## `PoolMetrics`

Metricas de operacion del AdaptivePool.

## `AdaptivePool`

Pool de workers con auto-escalado por carga del sistema.

### `submit(fn: Callable, \*args: Any, \*\*kwargs: Any) -> Future`

Envía una tarea al pool.

### `get\_metrics() -> PoolMetrics`

Retorna metricas actuales del pool.

### `shutdown(wait: bool = True) -> None`

Cierra el pool y libera recursos.
