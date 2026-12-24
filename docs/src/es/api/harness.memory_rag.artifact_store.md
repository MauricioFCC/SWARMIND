<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.artifact_store`

artifact\_store.py — Eviction de tool results grandes a disco (ADR-0074).

## `EvictionResult`

Resultado de una eviction.

## `ArtifactStore`

Store de artifacts en disco con preview + handle en contexto.

### `evict(content: str, force: bool = False) -> EvictionResult`

Persiste el contenido si excede el umbral y retorna el preview.

### `retrieve(handle: str, offset: int = 0) -> str`

Recupera el contenido completo del artifact desde ``offset``.
