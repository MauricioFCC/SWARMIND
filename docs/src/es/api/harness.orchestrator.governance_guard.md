<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.governance_guard`

GovernanceGuard — Constraint Pinning contra Governance Decay.

## `PinnedConstraint`

Restriccion de governance anclada (pinned) fuera de compaction.

## `GovernanceGuard`

Guardia de governance que implementa Constraint Pinning.

### `get\_pinned() -> list[PinnedConstraint]`

Retornar copia de la lista de constraints anclados.

### `get\_enabled() -> list[PinnedConstraint]`

Retornar solo los constraints habilitados.

### `get\_constraint(name: str) -> PinnedConstraint \| None`

Buscar un constraint por nombre.

### `add\_constraint(name: str, rule: str, severity: str = 'high', enabled: bool = True) -> None`

Anadir un nuevo constraint pinneado.

### `remove\_constraint(name: str) -> None`

Eliminar un constraint por nombre.

### `enable\_constraint(name: str) -> None`

Habilitar un constraint.

### `disable\_constraint(name: str) -> None`

Deshabilitar un constraint.

### `check(code: str) -> list[str]`

Verificar codigo contra todos los constraints habilitados.

### `get\_audit\_log() -> list[str]`

Obtener el log de auditoria de operaciones y verificaciones.

### `clear\_audit\_log() -> None`

Limpiar el log de auditoria.

### `get\_summary() -> dict[str, Any]`

Obtener resumen del estado actual del guardia.
