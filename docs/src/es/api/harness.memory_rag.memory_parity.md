<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.memory_parity`

Health-check de paridad de memoria (Item 4 — memoria-optimality).

## `ParityReport`

Resultado de ``audit\_parity``.

### `audit\_parity(db\_path: str \| Path) -> ParityReport`

Audita la paridad caches-vs-valor de la memoria central.

**Parámetros:**

- `db\_path`: Directorio ``data/lancedb`` de la memoria central.

**Retorna:** ParityReport con metricas y bandera de desbalance; report vacio si

**Retorna:** ``db\_path`` no existe.
