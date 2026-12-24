<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.context_window_manager.estimator`

Estimador de tokens para el paquete ``context\_window\_manager``.

## `TokenEstimator`

Estimador de tokens con tokenizador real y cache LRU.

### `count(text: str) -> int`

Cuenta tokens reales usando el tokenizador configurado.

### `truncate\_to\_token\_limit(text: str, max\_tokens: int) -> str`

Trunca texto para que no exceda max\_tokens.

**Parámetros:**

- `text`: Texto a truncar.
- `max\_tokens`: Maximo de tokens permitidos (min 1).

**Retorna:** Texto truncado que cumple con el limite.
