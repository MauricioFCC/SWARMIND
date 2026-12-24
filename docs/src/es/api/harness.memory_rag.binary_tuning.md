<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.binary_tuning`

Ajuste de oversampling del KNN binario por carga real (SPEC-0171).

## `OversampleTuner`

Control adaptativo del oversample del KNN binario.

### `value\_for(collection: str) -> int`

Oversample vigente para una coleccion.

**Parámetros:**

- `collection`: Coleccion consultada.

**Retorna:** Factor de oversampling en ``[min\_oversample, max\_oversample]``.

### `observe(collection: str, recall: float) -> int`

Actualiza el oversample con el recall medido de una query.

**Parámetros:**

- `collection`: Coleccion consultada.
- `recall`: Recall@k observado (0-1) frente al KNN exacto.

**Retorna:** Oversample ajustado.

### `stats() -> dict[str, Any]`

Resumen del control para telemetria.

**Retorna:** ``{collections, values, recalls, samples}``.
