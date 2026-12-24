<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.knowledge_catalog`

Catálogo de conocimiento: dual-store RuscaDB + grafo tipado.

## `CatalogStore(Protocol)`

Superficie mínima del store que el catálogo necesita (DI para tests).

### `insert(\*\_args: Any) -> list[str]`

Inserta filas y devuelve sus ids.

### `delete(\*\_args: Any) -> int`

Borra filas por id.

### `hybrid\_search(\*\_args: Any) -> list[dict[str, Any]]`

Búsqueda densa + BM25 fusionada con RRF.

### `get\_collection\_stats(\*\_args: Any) -> dict[str, Any]`

Estadísticas de la colección.

## `KnowledgeCatalog`

Catálogo dual-store: colección RuscaDB + grafo tipado.

### `index(entries: list[CatalogEntry]) -> dict[str, Any]`

Ingesta idempotente: dedupe por ID y versionado por hash.

### `search(query: str, \*, top\_k: int = 5, kind: EntryKind \| None = None, expand: bool = True, max\_neighbors: int = EXPAND\_SEEDS) -> list[dict[str, Any]]`

Búsqueda híbrida (dense + BM25 + grafo) con RRF.

### `stats() -> dict[str, Any]`

Resumen del catálogo por tipo y estado (desde el índice).

### `export(path: Path) -> Path`

Exporta el catálogo a JSON canónico (para versionar/compartir).

### `ingest(path: Path) -> dict[str, Any]`

Carga entradas desde un JSON de seed y las indexa.

### `context\_block(query: str, top\_k: int = 3) -> str`

Bloque markdown compacto del catálogo para inyectar en contexto.

### `record\_usage(query: str, catalog\_ids: list[str] \| tuple[str, ...] = (), \*, outcome: str = 'useful', note: str = '') -> UsageRecord \| None`

Registra una consulta y su resultado (append-only).

### `usage\_stats(top: int = 5) -> dict[str, object]`

Resumen del uso registrado y gaps abiertos.
