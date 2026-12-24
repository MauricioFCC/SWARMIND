<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.slm_router`

SlmRouter — SLM-first workers con escalación por confianza (ADR-0034).

## `SlmRouter`

Router de ejecución SLM-first con escalación por confianza.

### `decide(task\_type: str, difficulty: int) -> str`

Decide la ruta: "slm" \| "frontier".

### `execute(task\_type: str, difficulty: int, payload: dict) -> dict`

Ejecuta la tarea con la ruta decidida, escalando si es necesario.

### `stats() -> dict`

Resumen de tráfico para observabilidad (Golden Signals).
