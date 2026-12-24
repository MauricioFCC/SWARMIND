<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.scope_analyzer`

scope\_analyzer.py — Analiza el alcance de una tarea para escalar la cuadrilla.

## `ScopeEstimate`

Estimacion del alcance de una tarea.

## `ScopeAnalyzer`

Analiza el mensaje del usuario y determina cuantos agentes lanzar.

### `analyze(message: str) -> ScopeEstimate`

Analiza el mensaje y retorna una estimacion del alcance.

**Parámetros:**

- `message`: Mensaje del usuario describiendo la tarea.

**Retorna:** ScopeEstimate con numero de agentes necesarios.

### `get\_template\_name(scope: ScopeEstimate) -> str`

Retorna nombre descriptivo del template segun scope.

### `generate\_subtasks(scope: ScopeEstimate, base\_id: int = 0) -> list[dict]`

Genera subtareas dinamicamente segun el alcance (indices 0-based).
