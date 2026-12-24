<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.turbovec_adapter`

turbovec\_adapter.py — Adapter experimental turbovec (Search 9-13, ADR-0081).

### `is\_available() -> bool`

True si el binario turbovec esta en PATH.

### `filter\_allowlist(paths: list[str], allow: tuple[str, ...]) -> list[str]`

Filtra paths por prefijos allowlist (documentos objetivo/recientes).

## `TurboVecAdapter`

Adapter de busqueda turbovec con degradacion graceful.

### `search(query: str, top\_k: int = 5) -> list[str]`

Busca con turbovec (vacio si no disponible).
