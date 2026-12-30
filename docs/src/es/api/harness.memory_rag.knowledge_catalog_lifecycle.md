<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.knowledge_catalog_lifecycle`

Ciclo de vida del catalogo: insercion, versionado, historial y borrado.

### `utc\_now() -> str`

Instante UTC ISO-8601 usado como marca temporal del indice.

### `snapshot\_revision(previo: dict[str, Any], now: str) -> dict[str, Any]`

Snapshot auditable de la version previa reemplazada por una nueva.

### `new\_index\_entry(row\_id: str, huella: str, meta: dict[str, Any], now: str) -> dict[str, Any]`

Construye la entrada inicial del indice con marcas temporales.

### `refresh\_index\_entry(previo: dict[str, Any], row\_id: str, meta: dict[str, Any], now: str) -> None`

Actualiza metadata/row\_id conservando version e historial.

### `replace\_index\_entry(previo: dict[str, Any], row\_id: str, huella: str, meta: dict[str, Any], now: str) -> dict[str, Any]`

Construye entrada versionada con historial de supersesion.

### `temporal\_record(catalog\_id: str, previo: dict[str, Any] \| None) -> dict[str, Any] \| None`

Devuelve version, timestamps y revisiones de una entrada del indice.

## `CatalogLifecycleMixin`

Escritura, versionado, historial y borrado del catalogo.

### `remove(catalog\_id: str) -> bool`

Elimina una entrada de store, indice y grafo (fuente obsoleta).

**Parámetros:**

- `catalog\_id`: ID canonico de la entrada a eliminar.

**Retorna:** True si existia y se elimino; False si no estaba en el indice.

### `temporal\_record(catalog\_id: str) -> dict[str, Any] \| None`

Devuelve version, timestamps e historial de una entrada.

**Parámetros:**

- `catalog\_id`: ID canonico de la entrada.

**Retorna:** Dict con ``catalog\_id``, ``version``, ``created\_at``,

**Retorna:** ``updated\_at`` y ``revisions``; ``None`` si no existe.
