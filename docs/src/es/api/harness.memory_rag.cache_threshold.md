<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.cache_threshold`

Umbral adaptativo por prompt para el cache semantico (vCache, ICLR 2026).

## `AdaptiveThreshold`

Umbral aprendido por familia de prompt.

### `bucket(prompt: str) -> str`

Identificador estable de la familia del prompt.

**Parámetros:**

- `prompt`: Prompt normalizado.

**Retorna:** Hex corto del prefijo del prompt.

### `threshold\_for(prompt: str) -> float`

Umbral efectivo para un prompt.

**Parámetros:**

- `prompt`: Prompt normalizado.

**Retorna:** Umbral aprendido del cubo (o ``base``).

### `observe(prompt: str, correct: bool) -> float`

Actualiza el umbral con feedback de un hit.

**Parámetros:**

- `prompt`: Prompt que produjo el hit.
- `correct`: True si la respuesta cacheada fue correcta.

**Retorna:** Umbral actualizado.

### `stats() -> dict[str, Any]`

Resumen del aprendizaje para telemetria.

**Retorna:** ``{buckets, mean\_threshold, min, max}``.
