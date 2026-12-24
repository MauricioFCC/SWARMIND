<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.adaptive_planner.core`

AdaptivePlanner core — clase principal ``AdaptivePlanner``.

## `AdaptivePlanner(\_PSMASMixin, \_PersistenceMixin)`

Planificador adaptativo que aprende de ejecuciones anteriores.

### `choose\_strategy(task: str, task\_type: str \| None = None, force\_agent: str \| None = None, known\_strategy: PlanStrategy \| None = None, agents: list[str] \| None = None) -> PlanStrategy`

Elige la mejor estrategia de plan; activa PSMAS si hay 3+ agentes.

### `record\_feedback(feedback: PlanFeedback) -> None`

Registra feedback de una ejecucion y actualiza estadisticas.

### `get\_recommendation(task: str) -> dict[str, Any]`

Obtiene recomendacion completa para una tarea.

### `should\_replan(feedback: PlanFeedback, healing\_context: dict[str, Any] \| None = None) -> tuple[bool, str \| None]`

Determina si se debe re-planificar basado en feedback.

### `estimate\_levels(task: str, strategy: PlanStrategy) -> int`

Estima el número óptimo de niveles para una tarea.

**Parámetros:**

- `task`: Mensaje de la tarea.
- `strategy`: Estrategia elegida.

**Retorna:** Número de niveles recomendados.
