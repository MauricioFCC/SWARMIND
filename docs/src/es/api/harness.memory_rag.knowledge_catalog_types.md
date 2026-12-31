<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.knowledge_catalog_types`

Tipos, IDs canónicos y validación del catálogo de conocimiento.

## `EntryKind(str, Enum)`

Tipo de conocimiento catalogado.

## `EntryStatus(str, Enum)`

Estado de adopción de una entrada.

## `CatalogLink`

Arista tipada entre dos entradas del catálogo.

## `CatalogEntry`

Entrada del catálogo (inmutable y validada al construir).

### `canonical\_id(kind: EntryKind \| str, ref: str) -> str`

Normaliza una referencia a un ID canónico e idempotente.

**Parámetros:**

- `kind`: Tipo de entrada (enum o su valor).
- `ref`: URL, DOI, ``arXiv:...`` o un ID ya canónico.

**Retorna:** ID canónico estable ``<kind>:<slug>`` (nunca vacío).

### `catalog\_text(entry: CatalogEntry) -> str`

Construye el texto indexable (título, resumen, tags y conceptos).

### `content\_hash(entry: CatalogEntry) -> str`

SHA-256 del contenido canónico (detecta actualizaciones).

### `entry\_metadata(entry: CatalogEntry) -> dict[str, Any]`

Metadata JSON-serializable que viaja con el vector.

### `entry\_from\_json(item: dict[str, Any]) -> CatalogEntry`

Convierte un dict JSON (seed) en ``CatalogEntry`` validada.
