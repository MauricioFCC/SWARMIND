<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.request_governor`

request\_governor.py — Governor de requests locales (anti-tormenta/TDR).

### `safety\_margin\_mb() -> int`

Margen de VRAM (MB) efectivo (env o default).

### `estimate\_prompt\_tokens(text: str) -> int`

Estima tokens del prompt como ``ceil(len(bytes UTF-8) / 4)``.

## `CircuitBreaker`

Corta reintentos contra un modelo roto (fail-fast con probe).

### `allow(model: str) -> bool`

True si el modelo puede intentar (cerrado o probe half-open).

### `is\_open(model: str) -> bool`

True si el circuito del modelo esta abierto ahora.

### `record\_success(model: str) -> None`

Cierra el circuito del modelo (resetea fallos y probes).

### `record\_failure(model: str) -> None`

Suma un fallo; abre el circuito al llegar al umbral.

## `RequestGovernor`

Serializa + presupuesta + protege la inferencia local (thread-safe).

### `acquire(timeout: float \| None = None) -> bool`

Toma el slot de inferencia (max-1 local a la vez).

### `release() -> None`

Libera el slot de inferencia (siempre parear con ``acquire``).

### `slot(timeout: float \| None = None) -> Iterator[bool]`

Context manager del slot: ``with gov.slot() as ok: ...``.

### `allow(model: str) -> bool`

True si el circuito del modelo deja intentar (ver CircuitBreaker).

### `record\_success(model: str) -> None`

Registra exito del modelo (cierra su circuito).

### `record\_failure(model: str) -> None`

Registra fallo del modelo (puede abrir su circuito).

### `admit(prompt\_tokens: int, model\_ctx: int, free\_vram\_mb: int \| None, model\_footprint\_mb: int, \*, reserved\_tokens: int = DEFAULT\_RESERVED\_TOKENS, unloadable\_mb: int = 0) -> tuple[bool, str]`

Decide fail-fast si el request puede intentar en local.

### `get\_default\_governor() -> RequestGovernor`

Devuelve el governor global compartido (creacion thread-safe).
