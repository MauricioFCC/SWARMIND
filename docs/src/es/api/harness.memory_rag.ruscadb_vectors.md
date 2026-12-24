<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.ruscadb_vectors`

Cuantizacion RaBitQ y busquedas KNN sobre el C-ABI de RuscaDB.

### `quantize(vectors: Any, dim: int) -> tuple[bytes, list[float]]`

Cuantiza vectores f32 a codigos RaBitQ (1 bit por dimension).

### `search\_bq(handle: c\_void\_p, table: str, query: Any, top\_k: int = 10, oversample: int = 3) -> list[dict[str, object]]`

KNN binario RaBitQ con oversampling + rescore exacto float32.

### `search\_quantized(handle: c\_void\_p, table: str, query: Any, top\_k: int = 10) -> list[dict[str, object]]`

KNN cuantizado RaBitQ + rerank; devuelve ``[{id, distance}]``.

### `search\_filtered(handle: c\_void\_p, table: str, query: Any, allowed\_ids: list[str], top\_k: int = 10) -> list[dict[str, object]]`

KNN filtrado ACORN restringido a ``RecordId``; devuelve hits.
