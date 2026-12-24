<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.governance_agent`

Governance Agent — Framework de supervision para decisiones autonomicas.

## `DecisionStatus(str, Enum)`

_Sin docstring._

## `RiskLevel(str, Enum)`

_Sin docstring._

## `GovernanceRecord`

Registro de una decision de gobierno.

## `GovernanceAgent`

Agente de gobernanza para supervision de decisiones autonomicas.

### `register\_decision(agent: str, action: str, context: str = '', alternatives: list[str] \| None = None, justification: str = '') -> str`

Registrar una decision de un agente.

### `evaluate\_risk(decision\_id: str) -> RiskLevel`

Evaluar el nivel de riesgo de una decision.

### `approve(decision\_id: str, approved\_by: str = 'system') -> bool`

Aprobar una decision.

### `reject(decision\_id: str, reason: str = '') -> bool`

Rechazar una decision.

### `get\_pending() -> list[GovernanceRecord]`

Obtener decisiones pendientes de aprobacion.

### `get\_history(agent: str \| None = None) -> list[GovernanceRecord]`

Obtener historial de decisiones.
