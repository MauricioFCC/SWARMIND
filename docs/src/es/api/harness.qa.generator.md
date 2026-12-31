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

**Parámetros:**

- `caso`: Caso de prueba a validar.
- `especificacion`: Texto de especificacion original.

**Retorna:** GuardrailResult compuesto acumulando todas las violaciones.

**Lanza:**

- `TypeError`: Si caso no es instancia de TestCase.

### `generate(especificacion: str, lenguaje: str = 'python', framework: str = 'pytest', cantidad: int = 1) -> TestSuite`

Genera una suite de casos de prueba validados.

**Parámetros:**

- `especificacion`: Descripcion textual del componente a testear.
- `lenguaje`: Lenguaje de programacion destino.
- `framework`: Framework de testing.
- `cantidad`: Numero de casos a generar (default 1).

**Retorna:** TestSuite con los casos generados y validados.

**Lanza:**

- `ValueError`: Si cantidad < 1 o especificacion vacia.
