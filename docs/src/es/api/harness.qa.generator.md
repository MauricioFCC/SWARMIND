<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.qa.generator`

L3 — TestCaseGenerator: Generacion de casos de prueba con guardrails.

## `GuardrailType(Enum)`

Tipos de guardrail aplicables durante generacion.

## `GuardrailViolation`

Violacion de una regla de guardrail durante generacion.

## `GuardrailResult`

Resultado de la validacion de guardrails sobre un caso.

## `TestCase`

Caso de prueba generado por el sistema L3.

## `TestSuite`

Suite completa de casos generados.

## `TestCaseGenerator`

Generador de casos de prueba con guardrails anti-alucinacion.

### `validar\_caso(caso: TestCase, especificacion: str) -> GuardrailResult`

Ejecuta todos los guardrails activos sobre un caso.

### `generate(especificacion: str, lenguaje: str = 'python', framework: str = 'pytest', cantidad: int = 1) -> TestSuite`

Genera una suite de casos de prueba validados.
