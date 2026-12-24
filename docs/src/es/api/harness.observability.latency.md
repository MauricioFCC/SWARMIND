<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.observability.latency`

latency.py — Ventana acotada de latencias con percentiles (p50/p95/p99).

## `LatencyWindow`

Ventana deslizante thread-safe con resumen por percentiles.

### `observe(ms: float) -> None`

Registra una muestra en milisegundos.

**Parámetros:**

- `ms`: Duracion medida en milisegundos.

### `count() -> int`

Numero de muestras retenidas en la ventana.

### `stats() -> dict[str, float \| int]`

Resumen de la ventana actual.

**Retorna:** ``{count, mean, p50, p95, p99, max}``; latencias en milisegundos

**Retorna:** y ceros cuando la ventana esta vacia.
