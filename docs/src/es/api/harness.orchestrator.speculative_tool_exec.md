<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.speculative_tool_exec`

SpeculativeToolExecutor — Ejecución especulativa de tools (PASTE-lite, ADR-0034).

## `PatternLearner`

Aprende patrones (tool\_actual -> tool\_siguiente) de trayectorias reales.

### `observe(tool\_name: str, next\_tool: str \| None) -> None`

Registra una transición observada.

**Parámetros:**

- `tool\_name`: tool actual.
- `next\_tool`: tool siguiente (None si es la última).

### `predict(current\_tool: str, k: int = 3) -> list[tuple[str, float]]`

Predice las k tools siguientes más probables.

**Parámetros:**

- `current\_tool`: tool actual.
- `k`: cantidad máxima de predicciones.

**Retorna:** Lista de (tool, probabilidad empírica) ordenada desc, vacía si no

**Retorna:** hay historial.

## `SpeculativeToolExecutor`

Ejecutor especulativo de tools con aislamiento de resultados.

### `is\_eligible(tool: str) -> bool`

True si la tool puede ejecutarse especulativamente.

**Parámetros:**

- `tool`: nombre de la tool.

**Retorna:** False si está prohibida por side-effects o no registrada.

### `predict(current\_tool: str, k: int \| None = None) -> list[tuple[str, float]]`

Predice las próximas tools elegibles.

**Parámetros:**

- `current\_tool`: tool actual.
- `k`: top-k (default: max\_speculative).

**Retorna:** Lista de (tool, prob) solo con tools elegibles, ordenada desc.

### `run\_speculative(current\_tool: str, executor) -> dict[str, object]`

Pre-ejecuta las tools predichas y aísla sus resultados.

**Parámetros:**

- `current\_tool`: tool actual del agente.
- `executor`: callable(tool, params=None) -> resultado.

**Retorna:** Dict {tool: resultado} de las ejecuciones especulativas exitosas.

**Retorna:** Vacío si dry\_run, sin predicciones, o tools no elegibles.

### `confirm(tool: str) -> object \| None`

Recupera el resultado especulativo confirmado por el LLM.

**Parámetros:**

- `tool`: tool que el LLM decidió llamar.

**Retorna:** El resultado cacheado, o None si no se especuló (el llamador debe

**Retorna:** ejecutar la tool normalmente).

### `stats() -> dict`

Métricas de la especulación para observabilidad.

**Retorna:** Dict con speculative\_runs, predictions, hits, misses y hit\_rate.
