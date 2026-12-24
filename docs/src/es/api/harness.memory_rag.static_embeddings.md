<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.static_embeddings`

Static embeddings (model2vec) para SWARMIND — sin red ni GPU.

## `StaticEmbeddingAdapter`

Generador de embeddings estaticos (CPU, sin red).

### `embed(text: str) -> list[float]`

Genera un embedding para un texto.

**Parámetros:**

- `text`: Texto de entrada.

**Retorna:** Vector de floats de longitud ``dim``.

### `embed\_batch(texts: list[str]) -> list[list[float]]`

Genera embeddings para una lista de textos.

**Parámetros:**

- `texts`: Lista de textos.

**Retorna:** Lista de vectores.
