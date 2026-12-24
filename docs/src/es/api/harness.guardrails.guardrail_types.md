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

### `is\_pass() -> bool`

Indica si el resultado es completamente limpio.

### `merge(other: GuardrailResult) -> GuardrailResult`

Combina dos resultados, priorizando el veredicto mas restrictivo.

### `pass\_result(metadata: dict[str, Any] \| None = None) -> GuardrailResult`

Crea un resultado PASS limpio.

### `block\_result(reason: str, score: float = 1.0, metadata: dict[str, Any] \| None = None) -> GuardrailResult`

Crea un resultado BLOCK.

## `GuardrailRule`

Regla de guardrail configurable en el sistema.
