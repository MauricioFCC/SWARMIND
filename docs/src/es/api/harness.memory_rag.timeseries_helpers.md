<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.timeseries_helpers`

Helpers de time series para RuscaDB (Spec ruscadb-timeseries).

### `time\_bucket\_sql(collection: str, bucket\_sec: int, agg: str = 'COUNT(\*)', value\_col: str = '\*') -> str`

Genera RQL de time\_bucket.

**Parámetros:**

- `collection`: Coleccion destino (identificador validado).
- `bucket\_sec`: Ancho del bucket en segundos.
- `agg`: Agregado permitido (``COUNT(\*)`` por defecto).
- `value\_col`: Columna de valor; validada por contrato (reservada).

**Retorna:** Consulta RQL con bucketing temporal.

### `moving\_average\_sql(collection: str, window: int, value\_col: str = 'value') -> str`

Genera RQL de moving average (ventana sobre ``created\_at``).

**Parámetros:**

- `collection`: Coleccion destino (identificador validado).
- `window`: Filas de la ventana (entero >= 1).
- `value\_col`: Columna numerica a promediar (identificador validado).

**Retorna:** Consulta RQL con ``AVG(...) OVER``.

### `downsample\_sql(collection: str, bucket\_sec: int, agg: str = 'AVG') -> str`

Genera RQL de downsampling.

**Parámetros:**

- `collection`: Coleccion destino (identificador validado).
- `bucket\_sec`: Ancho del bucket en segundos.
- `agg`: Funcion de agregado permitida (``AVG`` por defecto).

**Retorna:** Consulta RQL que agrega ``value`` por bucket.
