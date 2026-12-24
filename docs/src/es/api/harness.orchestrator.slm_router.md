<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.slm_router`

SlmRouter — SLM-first workers con escalación por confianza (ADR-0034).

## `SlmRouter`

Router de ejecución SLM-first con escalación por confianza.

### `decide(task\_type: str, difficulty: int) -> str`

Decide la ruta: "slm" \| "frontier".

**Parámetros:**

- `task\_type`: tipo de tarea (ver SLM\_FRIENDLY\_TASKS).
- `difficulty`: nivel de dificultad 0..4 (DifficultyRouter).

**Retorna:** "slm" o "frontier".

### `execute(task\_type: str, difficulty: int, payload: dict) -> dict`

Ejecuta la tarea con la ruta decidida, escalando si es necesario.

**Parámetros:**

- `task\_type`: tipo de tarea.
- `difficulty`: dificultad 0..4.
- `payload`: datos de entrada para el backend.

**Retorna:** Dict con route ("slm"\|"frontier"), escalated (bool), y result

**Retorna:** (respuesta del backend elegido).

**Lanza:**

- `RuntimeError`: si la ruta requerida no tiene backend.

### `stats() -> dict`

Resumen de tráfico para observabilidad (Golden Signals).

**Retorna:** Dict con slm\_requests, frontier\_requests, escalations, slm\_ratio.
