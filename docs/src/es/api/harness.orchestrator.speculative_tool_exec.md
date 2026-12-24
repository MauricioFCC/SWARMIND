<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.speculative_tool_exec`

SpeculativeToolExecutor — Ejecución especulativa de tools (PASTE-lite, ADR-0034).

## `PatternLearner`

Aprende patrones (tool\_actual -> tool\_siguiente) de trayectorias reales.

### `observe(tool\_name: str, next\_tool: str \| None) -> None`

Registra una transición observada.

### `predict(current\_tool: str, k: int = 3) -> list[tuple[str, float]]`

Predice las k tools siguientes más probables.

## `SpeculativeToolExecutor`

Ejecutor especulativo de tools con aislamiento de resultados.

### `is\_eligible(tool: str) -> bool`

True si la tool puede ejecutarse especulativamente.

### `predict(current\_tool: str, k: int \| None = None) -> list[tuple[str, float]]`

Predice las próximas tools elegibles.

### `run\_speculative(current\_tool: str, executor) -> dict[str, object]`

Pre-ejecuta las tools predichas y aísla sus resultados.

### `confirm(tool: str) -> object \| None`

Recupera el resultado especulativo confirmado por el LLM.

### `stats() -> dict`

Métricas de la especulación para observabilidad.
