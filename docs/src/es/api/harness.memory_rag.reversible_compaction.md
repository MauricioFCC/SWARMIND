<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.reversible_compaction`

CCR reversible — Compress-Cache-Retrieve (Headroom, ADR-0033).

### `bm25\_like\_search(original: str, query: str, top\_k: int = 5) -> list[str]`

Busqueda BM25-like simple: puntua lineas por tokens de query presentes.

**Parámetros:**

- `original`: Texto sobre el que buscar.
- `query`: Consulta; se tokeniza por espacios en minusculas.
- `top\_k`: Numero maximo de lineas a retornar.

**Retorna:** Lista de lineas relevantes (subconjunto de las lineas del original).

## `ReversibleCompactor`

CCR reversible: compacta, cachea el original y permite recuperarlo.

### `compact(text: str, budget\_ratio: float = 0.6, min\_chars: int = 50) -> tuple[str, str, str]`

Compacta el texto, cachea el original y retorna (compacto, hash, original).

**Parámetros:**

- `text`: Texto a compactar.
- `budget\_ratio`: Fraccion del original a mantener al compactar.
- `min\_chars`: Umbral de longitud; textos mas cortos no se cachean.

**Retorna:** Tupla (texto\_compacto, hash, original\_cacheado).

### `retrieve(hash\_id: str, query: str = '') -> str \| None`

Recupera el original por hash, con busqueda BM25-like opcional.

**Parámetros:**

- `hash\_id`: Hash (id) del texto cacheado.
- `query`: Consulta opcional; si se provee, retorna las lineas mas
relevantes del original en vez del texto completo.

**Retorna:** Original completo (sin query), lineas relevantes (con query) o

**Retorna:** None si el hash no existe en el cache.

### `retrieve\_full(hash\_id: str) -> str \| None`

Recupera el original completo por hash.

**Parámetros:**

- `hash\_id`: Hash (id) del texto cacheado.

**Retorna:** Texto original completo o None si el hash no existe.

### `stats() -> dict`

Resume las metricas del compactor.

**Retorna:** Dict con total\_cached (archivos JSON en disco), total\_retrievals,

**Retorna:** hits, misses y cache\_size\_bytes (suma del tamano de los archivos).
