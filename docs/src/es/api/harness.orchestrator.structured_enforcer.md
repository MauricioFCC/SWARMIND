<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.structured_enforcer`

structured\_enforcer.py — Salida con schema + retry con feedback (ADR-0073).

## `StructuredEnforcementError(Exception)`

La salida no cumplio el schema tras agotar los retries.

### `action\_first\_instruction(max\_steps: int = 5) -> str`

Instruccion de formato Action-First (Search 9-13, i-have-adhd 40k★).

### `enforce\_schema(retry\_fn: Callable[[str], str], schema: dict, max\_retries: int = 2, instruction: str = 'Devuelve SOLO JSON valido conforme al schema.', strict\_keys: bool = False) -> dict`

Obtiene un dict conforme al schema con retries con feedback.
