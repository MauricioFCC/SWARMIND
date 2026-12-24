<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.token_budget.pools`

Modelos de pools de tokens: ``TokenPool`` y ``TokenBudget``.

## `TokenPool`

A single token pool with usage tracking.

### `can\_allocate(tokens: int) -> bool`

_Sin docstring._

### `allocate(tokens: int) -> int`

Allocate tokens from this pool. Returns actual tokens allocated.

### `commit(tokens: int) -> None`

Commit reserved tokens as used.

### `release(tokens: int) -> None`

Release reserved tokens back to pool.

### `reset() -> None`

_Sin docstring._

### `to\_dict() -> dict[str, Any]`

_Sin docstring._

## `TokenBudget`

Token budget for a single agent or session.

### `set\_confidence(confidence: float) -> None`

Set agent confidence level. Affects spending eligibility.

### `record\_failure(agent\_id: str, tokens\_used: int) -> None`

Registrar un fallo del agente y reducir presupuesto disponible.

**Parámetros:**

- `agent\_id`: Identificador del agente que falló.
- `tokens\_used`: Cantidad de tokens consumidos en el intento fallido.

### `request(pool\_name: str, tokens: int) -> int`

Request tokens from a specific pool.

### `commit(pool\_name: str, tokens: int) -> None`

Commit previously reserved tokens as used.

### `release(pool\_name: str, tokens: int) -> None`

Release reserved tokens back (e.g. if not needed).

### `snapshot() -> dict[str, Any]`

Return budget snapshot for monitoring/reporting.
