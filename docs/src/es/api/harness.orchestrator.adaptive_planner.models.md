<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.adaptive_planner.models`

Modelos del AdaptivePlanner — enums y dataclasses.

## `PlanStrategy(str, Enum)`

Estrategia de planificación disponible.

## `AdaptationTrigger(str, Enum)`

Razón por la que se gatilló una adaptación.

## `PlanFeedback`

Feedback de una ejecución de plan.

### `to\_dict() -> dict`

_Sin docstring._

## `StrategyStats`

Estadísticas de una estrategia de plan.

### `update(feedback: PlanFeedback) -> None`

Actualiza estadísticas con un feedback.

### `to\_dict() -> dict`

_Sin docstring._

## `PhasePlan`

Plan de fases PSMAS para un conjunto de agentes.

### `to\_dict() -> dict`

_Sin docstring._
