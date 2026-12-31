<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.ruscadb_vectors`

Cuantizacion RaBitQ y busquedas KNN sobre el C-ABI de RuscaDB.

### `quantize(vectors: Any, dim: int) -> tuple[bytes, list[float]]`

Cuantiza vectores f32 a codigos RaBitQ (1 bit por dimension).

**Parámetros:**

- `vectors`: Matriz ``(n, dim)`` o vector unico.
- `dim`: Dimension de los vectores.

**Retorna:** ``(codigos, normas)``: ``n \* ceil(dim/8)`` bytes y ``n`` normas.

**Lanza:**

- `RuscadbError`: si la DLL no exporta ``ruscadb\_quantize`` o el motor
rechaza la entrada.

### `search\_bq(handle: c\_void\_p, table: str, query: Any, top\_k: int = 10, oversample: int = 3) -> list[dict[str, object]]`

KNN binario RaBitQ con oversampling + rescore exacto float32.

**Parámetros:**

- `handle`: Handle abierto.
- `table`: Tabla con indice vectorial.
- `query`: Vector de consulta.
- `top\_k`: Resultados deseados.
- `oversample`: Candidatos antes del rescore (>= 1).

**Retorna:** Lista de ``{"id": RecordId, "distance": float}`` ordenada por distancia.

**Lanza:**

- `RuscadbError`: si la DLL no exporta ``ruscadb\_search\_bq`` o el motor
rechaza la consulta.

### `search\_quantized(handle: c\_void\_p, table: str, query: Any, top\_k: int = 10) -> list[dict[str, object]]`

KNN cuantizado RaBitQ + rerank; devuelve ``[{id, distance}]``.

### `search\_filtered(handle: c\_void\_p, table: str, query: Any, allowed\_ids: list[str], top\_k: int = 10) -> list[dict[str, object]]`

KNN filtrado ACORN restringido a ``RecordId``; devuelve hits.
