<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.delegation_scope`

delegation\_scope.py — Scope de delegacion inmutable parent-owned (ADR-0098).

## `DelegationScope`

Statement inmutable de alcance de delegacion.

### `allows(skill: str, action: str) -> bool`

True si el par (skill, accion) esta permitido.

**Parámetros:**

- `skill`: Skill solicitada.
- `action`: Accion solicitada.

**Retorna:** True solo si ambos estan en el statement.

### `issue\_scope(task\_id: str, skills: tuple[str, ...], actions: tuple[str, ...]) -> DelegationScope`

Emite un scope parent-owned (validado).

**Parámetros:**

- `task\_id`: ID de la tarea.
- `skills`: Skills permitidas (no vacio).
- `actions`: Acciones permitidas (no vacio).

**Retorna:** DelegationScope frozen.

**Lanza:**

- `ValueError`: Si skills o actions estan vacios (WHAT+WHY+WHERE).
