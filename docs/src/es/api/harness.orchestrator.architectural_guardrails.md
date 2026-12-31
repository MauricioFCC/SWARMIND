<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.architectural_guardrails`

architectural\_guardrails.py — Validacion de reglas arquitectonicas en codigo generado.

## `GuardrailViolation`

Una violacion de una regla arquitectonica.

## `GuardrailResult`

Resultado de la validacion de guardrails.

### `summary() -> str`

Resumen legible del resultado.

### `check\_type\_hints(source: str, filename: str) -> GuardrailResult`

Toda funcion publica debe tener type hints.

### `check\_function\_length(source: str, filename: str, max\_lines: int = 60) -> GuardrailResult`

Ninguna funcion debe exceder max\_lines.

### `check\_no\_except\_pass(source: str, filename: str) -> GuardrailResult`

Prohibido except: pass sin logger.

### `check\_forbidden\_imports(source: str, filename: str, forbidden: list[str] \| None = None) -> GuardrailResult`

Verifica que no haya imports prohibidos.

### `builtin\_guardrails() -> list[GuardrailFn]`

Retorna la lista de guardrails predefinidos.

### `check\_all(source: str, filename: str = '<string>', guardrails: list[GuardrailFn] \| None = None) -> GuardrailResult`

Ejecuta todos los guardrails sobre el codigo.

**Parámetros:**

- `source`: Codigo fuente a validar.
- `filename`: Nombre del archivo (opcional).
- `guardrails`: Lista de funciones guardrail. Default: builtin\_guardrails().

**Retorna:** GuardrailResult con todas las violaciones encontradas.
