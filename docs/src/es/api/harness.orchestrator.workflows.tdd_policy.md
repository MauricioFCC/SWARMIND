<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.workflows.tdd_policy`

tdd\_policy.py - TDDPolicyEngine (H1): autoridad TDD "model proposes, engine disposes".

## `PolicyContext`

Contexto de politica TDD de una tarea evaluada por TDDPolicyEngine.

## `PolicyVerdict`

Veredicto del TDDPolicyEngine con trazabilidad completa.

### `summary() -> str`

Genera un resumen legible del veredicto para logs y humanos.

**Retorna:** Texto con el estado (APROBADO/BLOQUEADO), los checks ejecutados

**Retorna:** y las razones del veredicto.

## `TDDPolicyEngine`

Gate maestro TDD: decide si el cambio propuesto permite emitir DONE.

### `evaluate(ctx: PolicyContext) -> PolicyVerdict`

Ejecuta todos los checks del gate maestro y devuelve el veredicto.

**Parámetros:**

- `ctx`: Contexto de la tarea a evaluar.

**Retorna:** PolicyVerdict con allowed=True solo si todos los checks pasan;

**Retorna:** los checks ejecutados quedan en gate\_checks para trazabilidad.

### `can\_emit\_done(ctx: PolicyContext) -> tuple[bool, str]`

API corta para el orchestrator: True solo si el veredicto lo permite.

**Parámetros:**

- `ctx`: Contexto de la tarea a evaluar.

**Retorna:** permitido es True si todos los checks

**Retorna:** pasaron, y el mensaje es el summary legible del veredicto.

### `hash\_tests(test\_sources: tuple[str, ...]) -> str`

Firma los archivos de test con sha256 (firma anti-gaming).

**Parámetros:**

- `test\_sources`: Rutas de los archivos de test a firmar.

**Retorna:** Hash sha256 hex del contenido concatenado de todos los archivos.

**Lanza:**

- `FileNotFoundError`: Si alguna ruta no existe, con WHAT+WHY+WHERE.
