<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.idempotency_guard`

idempotency\_guard.py — Guard de efectos distribuidos por idempotency key (ADR-0076).

## `KeyPayloadMismatch(RuntimeError)`

El idempotency key se reuso con un payload distinto (efecto ambiguo).

## `GuardedResult`

Resultado de una ejecucion guardada.

## `IdempotencyGuard`

Guard de idempotencia: 1 efecto por (key, payload), replays medidos.

### `run(idempotency\_key: str, payload: str, execute\_fn) -> GuardedResult`

Ejecuta (o replay) el efecto con guard de idempotencia.

**Parámetros:**

- `idempotency\_key`: Clave unica del efecto (no vacia).
- `payload`: Payload serializado del efecto.
- `execute\_fn`: Callable (payload) -> resultado; SOLO se llama en
el primer intento del par (key, payload).

**Retorna:** GuardedResult con la salida y flag replayed.

**Lanza:**

- `ValueError`: Si el key esta vacio (WHAT+WHY+WHERE).
- `KeyPayloadMismatch`: Si el key se reuso con payload distinto.
