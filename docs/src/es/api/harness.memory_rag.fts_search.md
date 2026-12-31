<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.fts_search`

FTS Search — Full-text search sobre memoria (inspirado en SQLite FTS5).

## `FTSSearch`

Full-text search sobre documentos indexados.

### `index(doc\_id: str, content: str, metadata: dict[str, Any] \| None = None, domain: str = 'general') -> bool`

Indexa un documento para busqueda full-text.

**Parámetros:**

- `doc\_id`: Identificador unico del documento.
- `content`: Contenido textual a indexar.
- `metadata`: Metadatos opcionales (dict).
- `domain`: Dominio del documento.

**Retorna:** True si se indexo correctamente.

### `index\_batch(documents: list[tuple[str, str, dict[str, Any] \| None, str]]) -> int`

Indexa multiples documentos en batch.

**Parámetros:**

- `documents`: Lista de (doc\_id, content, metadata, domain).

**Retorna:** Numero de documentos indexados.

### `search(query: str, top\_k: int = 10, domain\_filter: str \| None = None) -> list[dict[str, Any]]`

Busca documentos por contenido full-text.

**Parámetros:**

- `query`: Texto a buscar.
- `top\_k`: Maximo resultados.
- `domain\_filter`: Filtrar por dominio.

**Retorna:** Lista de dicts con: id, score, snippet, metadata.

### `delete(doc\_id: str) -> bool`

Delete a document from the index.

### `clear() -> None`

Clear all indexed documents.

### `get\_stats() -> dict[str, Any]`

Get search index statistics.

### `close() -> None`

Close the database connection.
