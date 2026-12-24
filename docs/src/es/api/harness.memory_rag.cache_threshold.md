<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.cache_threshold`

Umbral adaptativo por prompt para el cache semantico (vCache, ICLR 2026).

## `AdaptiveThreshold`

Umbral aprendido por familia de prompt.

### `bucket(prompt: str) -> str`

Identificador estable de la familia del prompt.

### `threshold\_for(prompt: str) -> float`

Umbral efectivo para un prompt.

### `observe(prompt: str, correct: bool) -> float`

Actualiza el umbral con feedback de un hit.

### `stats() -> dict[str, Any]`

Resumen del aprendizaje para telemetria.
