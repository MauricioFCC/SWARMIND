<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.artifact_store`

artifact\_store.py — Eviction de tool results grandes a disco (ADR-0074).

## `EvictionResult`

Resultado de una eviction.

## `ArtifactStore`

Store de artifacts en disco con preview + handle en contexto.

### `evict(content: str, force: bool = False) -> EvictionResult`

Persiste el contenido si excede el umbral y retorna el preview.

**Parámetros:**

- `content`: Contenido crudo del tool result (puede ser vacio).
- `force`: Persistir aunque este bajo el umbral (testing).

**Retorna:** EvictionResult con el inline a insertar en contexto.

### `retrieve(handle: str, offset: int = 0) -> str`

Recupera el contenido completo del artifact desde ``offset``.

**Parámetros:**

- `handle`: Identificador del artifact.
- `offset`: Linea inicial (0-based).

**Retorna:** Contenido desde la linea ``offset`` (completo si offset=0).

**Lanza:**

- `FileNotFoundError`: Si el handle no existe (WHAT+WHY+WHERE).
- `ValueError`: Si el offset es negativo.
