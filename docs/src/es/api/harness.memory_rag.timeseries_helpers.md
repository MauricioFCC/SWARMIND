<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.timeseries_helpers`

Helpers de time series para RuscaDB (Spec ruscadb-timeseries).

### `time\_bucket\_sql(collection: str, bucket\_sec: int, agg: str = 'COUNT(\*)', value\_col: str = '\*') -> str`

Genera RQL de time\_bucket.

### `moving\_average\_sql(collection: str, window: int, value\_col: str = 'value') -> str`

Genera RQL de moving average (ventana sobre ``created\_at``).

### `downsample\_sql(collection: str, bucket\_sec: int, agg: str = 'AVG') -> str`

Genera RQL de downsampling.
