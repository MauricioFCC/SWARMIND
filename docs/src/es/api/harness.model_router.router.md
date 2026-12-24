<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.router`

ModelRouter — Enrutamiento optimizado por complejidad semántica (ADR-0041 H7).

## `ModelRoute`

Resultado de routing de modelo.

## `ModelRouteResult`

Contenedor retornado por ModelRouter.route().

## `ModelRouter`

Enrutador de modelo optimizado usando heurísticas semánticas.

### `attach\_affinity(affinity) -> None`

Enlaza un SessionAffinityRouter (SAAR, ADR-0073/0082).

### `route(task\_text: str, preferred\_provider: str \| None = None, model\_preference: str \| None = None, session\_id: str \| None = None) -> ModelRouteResult`

Enruta una tarea al modelo appropriate.

### `route\_with\_fallback(task\_text: str, small\_fn: Callable[[str], Any], frontier\_fn: Callable[[str], Any]) -> Any`

Ejecutar small first; escalar a frontier si falla o confidence baja.

### `get\_provider\_for\_route(route: str, task\_complexity: str \| None = None) -> str \| None`

Sugiere un proveedor LLM basándose en la ruta y complejidad.

### `execute(task: str, agent\_role: str = '\*') -> ExecutionResult`

Enruta y ejecuta una tarea en el modelo apropiado (compat legacy).

### `create\_model\_router(threshold: float = DEFAULT\_THRESHOLD) -> ModelRouter`

Factory function para crear instancia de ModelRouter optimizado.
