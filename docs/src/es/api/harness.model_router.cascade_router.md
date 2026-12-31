<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.cascade_router`

cascade\_router.py — Patron STEER-lite: intenta small, escala si hay duda.

## `TierPrice`

Precio USD por millon de tokens de un tier.

## `CascadeAttempt`

Un intento de la cascada (auditable para calibracion offline).

## `CascadeResult`

Resultado de la cascada con log de intentos y costo total.

## `CascadeRouter`

Ejecutor en cascada small -> frontier con gate de confianza.

### `run(task: str, execute\_fn: Callable[[str, str], tuple[float, int, int]], force\_tier: str \| None = None) -> CascadeResult`

Ejecuta la cascada sobre la tarea.

**Parámetros:**

- `task`: Texto de la tarea (no vacio).
- `execute\_fn`: (tier, task) -> (confidence, in\_tokens, out\_tokens).
- `force\_tier`: Si se indica, ejecuta solo ese tier (escape hatch).

**Retorna:** CascadeResult con ruta final, intentos y costo total.

**Lanza:**

- `ValueError`: Si task esta vacio o el tier es desconocido.

### `plan\_cost\_aware\_escalation(input\_tokens: int, output\_tokens: int, first\_tier: str = 'small', threshold: float = COST\_ESCALATION\_THRESHOLD\_USD) -> tuple[str, ...]`

Plan de escalera consciente de costo (ADR fr-0001, mejora 1).

**Parámetros:**

- `input\_tokens`: Tokens de entrada estimados de la tarea.
- `output\_tokens`: Tokens de salida estimados de la tarea.
- `first\_tier`: Tier inicial de la escalera (default ``small``).
- `threshold`: Umbral USD de escalada cara.

**Retorna:** Tupla ordenada de tiers a intentar.

**Lanza:**

- `ValueError`: Si ``first\_tier`` no esta en la tabla de precios.
