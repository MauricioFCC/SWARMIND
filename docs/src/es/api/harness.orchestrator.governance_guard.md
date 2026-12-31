<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.governance_guard`

GovernanceGuard — Constraint Pinning contra Governance Decay.

## `PinnedConstraint`

Restriccion de governance anclada (pinned) fuera de compaction.

## `GovernanceGuard`

Guardia de governance que implementa Constraint Pinning.

### `get\_pinned() -> list[PinnedConstraint]`

Retornar copia de la lista de constraints anclados.

**Retorna:** List[PinnedConstraint]: Copia inmutable de constraints activos.

### `get\_enabled() -> list[PinnedConstraint]`

Retornar solo los constraints habilitados.

**Retorna:** List[PinnedConstraint]: Constraints con enabled=True.

### `get\_constraint(name: str) -> PinnedConstraint \| None`

Buscar un constraint por nombre.

**Parámetros:**

- `name`: Nombre del constraint.

**Retorna:** Optional[PinnedConstraint]: El constraint si existe, None si no.

### `add\_constraint(name: str, rule: str, severity: str = 'high', enabled: bool = True) -> None`

Anadir un nuevo constraint pinneado.

**Parámetros:**

- `name`: Identificador unico del constraint.
- `rule`: Descripcion de la regla.
- `severity`: Nivel de severidad ('critical', 'high', 'medium', 'low').
- `enabled`: Si comienza activo.

**Lanza:**

- `ValueError`: Si ya existe un constraint con ese nombre.

### `remove\_constraint(name: str) -> None`

Eliminar un constraint por nombre.

**Parámetros:**

- `name`: Nombre del constraint a eliminar.

**Lanza:**

- `ValueError`: Si el constraint no existe.

### `enable\_constraint(name: str) -> None`

Habilitar un constraint.

**Parámetros:**

- `name`: Nombre del constraint.

**Lanza:**

- `ValueError`: Si el constraint no existe.

### `disable\_constraint(name: str) -> None`

Deshabilitar un constraint.

**Parámetros:**

- `name`: Nombre del constraint.

**Lanza:**

- `ValueError`: Si el constraint no existe.

### `check(code: str) -> list[str]`

Verificar codigo contra todos los constraints habilitados.

**Parámetros:**

- `code`: Codigo fuente a verificar.

**Retorna:** List[str]: Lista de mensajes de violacion con formato '[severity] rule'.
       Retorna lista vacia si no hay violaciones.

### `get\_audit\_log() -> list[str]`

Obtener el log de auditoria de operaciones y verificaciones.

**Retorna:** List[str]: Copia del log cronologico de eventos.

### `clear\_audit\_log() -> None`

Limpiar el log de auditoria.

### `get\_summary() -> dict[str, Any]`

Obtener resumen del estado actual del guardia.

**Retorna:** Dict con total de constraints, habilitados, deshabilitados,

**Retorna:** y severidades.
