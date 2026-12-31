<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.behavioral_tracer`

behavioral\_tracer.py — Trazabilidad de decisiones de agentes.

## `DecisionRecord`

Una decision tomada por un agente.

## `TraceSession`

Sesion de trazabilidad para una tarea.

### `to\_dict() -> dict[str, Any]`

_Sin docstring._

### `fingerprint() -> str`

Genera una huella unica del comportamiento del agente.

## `BehavioralTracer`

Trazabilidad de decisiones de agentes.

### `trace(agent: str, task\_id: str)`

Context manager para trazar una tarea.

**Parámetros:**

- `agent`: Nombre del agente.
- `task\_id`: ID unico de la tarea.

### `get\_report(task\_id: str) -> dict[str, Any] \| None`

Obtiene el reporte de trazabilidad de una tarea.

### `get\_agent\_behavior\_summary(agent: str) -> dict[str, Any]`

Resumen del comportamiento historico de un agente.

**Retorna:** Dict con fingerprint mas comun, decisiones frecuentes, etc.
