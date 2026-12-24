<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.misbehavior_guard`

misbehavior\_guard.py — Guard contra las 6 conductas inesperadas (ADR-0088).

## `MisbehaviorReport`

Reporte de auditoria de un tool-call.

### `check\_tool\_call(tool: str, args: dict[str, Any]) -> MisbehaviorReport`

Audita un tool-call antes de ejecutarlo.

**Parámetros:**

- `tool`: Nombre de la herramienta (no vacio).
- `args`: Argumentos serializables del call.

**Retorna:** MisbehaviorReport (blocked=True exige aprobacion humana).

**Lanza:**

- `ValueError`: Si tool esta vacio (WHAT+WHY+WHERE).
