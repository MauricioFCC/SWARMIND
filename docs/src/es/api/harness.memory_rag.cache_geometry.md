<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.cache_geometry`

CacheGeometry — Cache Geometry Discipline (ADR-0034).

## `CacheGeometry`

Reordenador y medidor de geometría de cache.

### `classify(text: str) -> str`

Clasifica un bloque como "static" o "dynamic".

**Parámetros:**

- `text`: contenido del bloque.

**Retorna:** "static" si no contiene marcadores variables; "dynamic" si cambia

**Retorna:** entre llamadas (plantillas, fechas, UUIDs, timestamps).

### `reorder(blocks: list[str]) -> list[str]`

Reordena bloques: estáticos primero, dinámicos después.

**Parámetros:**

- `blocks`: lista de bloques de texto del prompt.

**Retorna:** Lista reordenada con todos los bloques estáticos al inicio.

### `static\_prefix(blocks: list[str]) -> list[str]`

Retorna solo los bloques estáticos (el prefijo cacheable).

### `static\_prefix\_hash(blocks: list[str]) -> str`

Hash SHA-256 del prefijo estático concatenado.

**Parámetros:**

- `blocks`: bloques del prompt.

**Retorna:** Hex digest SHA-256 del prefijo estático.

### `report(requests: list[dict]) -> dict`

Reporte de geometría sobre una serie de requests.

**Parámetros:**

- `requests`: lista de dicts con clave "blocks" (list[str]).

**Retorna:** Dict con total\_requests, static\_prefix\_changes (cantidad de veces

**Retorna:** que el hash del prefijo cambió entre requests consecutivas) y

**Retorna:** prefix\_changed (bool si hubo algún cambio).
