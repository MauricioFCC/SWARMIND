<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.parallel.io_fusion`

Async I/O Fusion — BatchAccumulator para operaciones I/O batch.

## `BatchStats`

Estadisticas de operacion del BatchAccumulator.

## `BatchAccumulator`

Acumulador de items para I/O batch fusionado.

### `add(item: T) -> bool`

Agrega un item al buffer. Dispara flush si se alcanza el limite.

**Parámetros:**

- `item`: Item a agregar al batch.

**Retorna:** True si se agrego, False si el buffer esta lleno (backpressure).

### `flush() -> int`

Forza un flush del buffer actual.

**Retorna:** Numero de items descargados.

### `close() -> int`

Cierra el acumulador, forzando flush final.

**Retorna:** Numero de items descargados en flush final.

### `stats() -> BatchStats`

Retorna estadisticas actuales del acumulador.

**Retorna:** BatchStats con metricas acumuladas.
