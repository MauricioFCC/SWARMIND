<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.delegation_scope`

delegation\_scope.py — Scope de delegacion inmutable parent-owned (ADR-0098).

## `DelegationScope`

Statement inmutable de alcance de delegacion.

### `allows(skill: str, action: str) -> bool`

True si el par (skill, accion) esta permitido.

### `issue\_scope(task\_id: str, skills: tuple[str, ...], actions: tuple[str, ...]) -> DelegationScope`

Emite un scope parent-owned (validado).
