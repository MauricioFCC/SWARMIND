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

**Parámetros:**

- `entries`: Entradas validadas a indexar.

**Retorna:** Reporte ``{"inserted", "updated", "skipped", "errors"}``.

### `remove(catalog\_id: str) -> bool`

Elimina una entrada de store, indice y grafo (fuente obsoleta).

**Parámetros:**

- `catalog\_id`: ID canonico de la entrada a eliminar.

**Retorna:** True si existia y se elimino; False si no estaba en el indice.

### `search(query: str, \*, top\_k: int = 5, kind: EntryKind \| None = None, expand: bool = True, max\_neighbors: int = EXPAND\_SEEDS) -> list[dict[str, Any]]`

Búsqueda híbrida (dense + BM25 + grafo) con RRF.

**Parámetros:**

- `query`: Texto de consulta.
- `top\_k`: Número máximo de resultados.
- `kind`: Filtra por tipo de entrada.
- `expand`: Expande el grafo desde las mejores semillas.
- `max\_neighbors`: Semillas del ranking que se expanden.

**Retorna:** Lista de hits ``{catalog\_id, kind, title, url, score, sources}``.

### `stats() -> dict[str, Any]`

Resumen del catálogo por tipo y estado (desde el índice).

### `export(path: Path) -> Path`

Exporta el catálogo a JSON canónico (para versionar/compartir).

### `ingest(path: Path) -> dict[str, Any]`

Carga entradas desde un JSON de seed y las indexa.

### `context\_block(query: str, top\_k: int = 3) -> str`

Bloque markdown compacto del catálogo para inyectar en contexto.

**Parámetros:**

- `query`: Necesidad de conocimiento (tarea, técnica, arquitectura).
- `top\_k`: Máximo de entradas a incluir.

**Retorna:** Texto listo para prompt ('' si no hay coincidencias).

### `record\_usage(query: str, catalog\_ids: list[str] \| tuple[str, ...] = (), \*, outcome: str = 'useful', note: str = '') -> UsageRecord \| None`

Registra una consulta y su resultado (append-only).

**Parámetros:**

- `query`: Necesidad consultada.
- `catalog\_ids`: Entradas usadas (vacío en ``missing``).
- `outcome`: ``useful``, ``stale`` o ``missing``.
- `note`: Comentario (qué faltó o cómo se aplicó).

**Retorna:** El registro escrito, o ``None`` si el catálogo es en memoria.

### `usage\_stats(top: int = 5) -> dict[str, object]`

Resumen del uso registrado y gaps abiertos.
