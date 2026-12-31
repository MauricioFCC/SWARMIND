<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.semantic_cache.models`

Modelo de entrada de cache del paquete ``semantic\_cache``.

## `CacheEntry`

A single cache entry.

### `is\_expired() -> bool`

Check if this entry has exceeded its TTL.

### `to\_dict() -> dict[str, Any]`

Serialize for LanceDB storage.
