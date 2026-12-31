<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.dreaming`

DreamingConsolidator — Dreaming-lite (ADR-0034).

### `jaccard\_similarity(a: str, b: str) -> float`

Similitud de Jaccard entre dos textos (conjunto de palabras).

**Parámetros:**

- `a`: primer texto.
- `b`: segundo texto.

**Retorna:** Fracción de palabras compartidas sobre la unión (0..1).

## `ConsolidationResult`

Resultado de una consolidación.

## `DreamingConsolidator`

Consolida entradas de memoria (dedup + stale + compactación).

### `consolidate(entries: list[dict[str, Any]]) -> ConsolidationResult`

Consolida una lista de entradas sin mutar el input.

**Parámetros:**

- `entries`: lista de dicts con claves key, content, reference\_count,
age\_days, updated\_at (fecha ISO).

**Retorna:** ConsolidationResult con las entradas consolidadas.

### `consolidate\_dir(source: str \| Path, dest: str \| Path \| None = None) -> ConsolidationResult`

Consolida todos los JSON de un directorio y escribe el resultado.

**Parámetros:**

- `source`: directorio con archivos \*.json de entradas.
- `dest`: directorio destino (se crea si no existe). Si es None, se
escribe en source/consolidated/.

**Retorna:** ConsolidationResult con el resultado.

**Lanza:**

- `FileNotFoundError`: si el directorio source no existe.
