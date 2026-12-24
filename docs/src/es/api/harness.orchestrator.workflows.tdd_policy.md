<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.workflows.tdd_policy`

tdd\_policy.py - TDDPolicyEngine (H1): autoridad TDD "model proposes, engine disposes".

## `PolicyContext`

Contexto de politica TDD de una tarea evaluada por TDDPolicyEngine.

## `PolicyVerdict`

Veredicto del TDDPolicyEngine con trazabilidad completa.

### `summary() -> str`

Genera un resumen legible del veredicto para logs y humanos.

## `TDDPolicyEngine`

Gate maestro TDD: decide si el cambio propuesto permite emitir DONE.

### `evaluate(ctx: PolicyContext) -> PolicyVerdict`

Ejecuta todos los checks del gate maestro y devuelve el veredicto.

### `can\_emit\_done(ctx: PolicyContext) -> tuple[bool, str]`

API corta para el orchestrator: True solo si el veredicto lo permite.

### `hash\_tests(test\_sources: tuple[str, ...]) -> str`

Firma los archivos de test con sha256 (firma anti-gaming).
