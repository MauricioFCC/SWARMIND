<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.structured_enforcer`

structured\_enforcer.py — Salida con schema + retry con feedback (ADR-0073).

## `StructuredEnforcementError(Exception)`

La salida no cumplio el schema tras agotar los retries.

### `action\_first\_instruction(max\_steps: int = 5) -> str`

Instruccion de formato Action-First (Search 9-13, i-have-adhd 40k★).

**Parámetros:**

- `max\_steps`: Maximo de pasos numerados (> 0).

**Retorna:** Texto de instruccion listo para inyectar.

**Lanza:**

- `ValueError`: Si max\_steps < 1 (WHAT+WHY+WHERE).

### `enforce\_schema(retry\_fn: Callable[[str], str], schema: dict, max\_retries: int = 2, instruction: str = 'Devuelve SOLO JSON valido conforme al schema.', strict\_keys: bool = False) -> dict`

Obtiene un dict conforme al schema con retries con feedback.

**Parámetros:**

- `retry\_fn`: (feedback) -> raw del modelo.
- `schema`: JSON schema simplificado (type/required/properties/minimum).
- `max\_retries`: Intentos adicionales tras el primero.
- `instruction`: Feedback inicial (prompt de formato).
- `strict\_keys`: True rechaza keys fuera del schema.

**Retorna:** Dict validado (lanza ValueError si schema vacio o

**Retorna:** StructuredEnforcementError tras agotar los retries).
