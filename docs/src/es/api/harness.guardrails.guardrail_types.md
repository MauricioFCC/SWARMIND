<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.guardrails.guardrail_types`

guardrail\_types — Enumeraciones y dataclasses del sistema de guardrails.

## `GuardrailVerdict(Enum)`

Veredicto de un guardrail tras evaluar un texto.

## `GuardrailLayer(Enum)`

Capas de proteccion del sistema de guardrails.

## `GuardrailSeverity(Enum)`

Nivel de severidad de una regla de guardrail.

## `GuardrailResult`

Resultado de la evaluacion de uno o varios guardrails.

### `is\_blocked() -> bool`

Indica si el resultado implica bloqueo de la operacion.

**Retorna:** True si el veredicto es BLOCK.

### `is\_pass() -> bool`

Indica si el resultado es completamente limpio.

**Retorna:** True si el veredicto es PASS.

### `merge(other: GuardrailResult) -> GuardrailResult`

Combina dos resultados, priorizando el veredicto mas restrictivo.

**Parámetros:**

- `other`: Otro GuardrailResult a fusionar.

**Retorna:** Nuevo GuardrailResult combinado.

### `pass\_result(metadata: dict[str, Any] \| None = None) -> GuardrailResult`

Crea un resultado PASS limpio.

**Parámetros:**

- `metadata`: Metadatos opcionales.

**Retorna:** GuardrailResult con verdict PASS y score 0.

### `block\_result(reason: str, score: float = 1.0, metadata: dict[str, Any] \| None = None) -> GuardrailResult`

Crea un resultado BLOCK.

**Parámetros:**

- `reason`: Descripcion de la violacion.
- `score`: Puntaje de riesgo (default 1.0).
- `metadata`: Metadatos opcionales.

**Retorna:** GuardrailResult con verdict BLOCK.

## `GuardrailRule`

Regla de guardrail configurable en el sistema.
