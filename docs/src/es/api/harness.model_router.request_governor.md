<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.request_governor`

request\_governor.py — Governor de requests locales (anti-tormenta/TDR).

### `safety\_margin\_mb() -> int`

Margen de VRAM (MB) efectivo (env o default).

**Retorna:** MB a reservar siempre (minimo 0).

### `estimate\_prompt\_tokens(text: str) -> int`

Estima tokens del prompt como ``ceil(len(bytes UTF-8) / 4)``.

**Parámetros:**

- `text`: Prompt a estimar.

**Retorna:** Tokens estimados (>= 0; 0 si vacio).

## `CircuitBreaker`

Corta reintentos contra un modelo roto (fail-fast con probe).

### `allow(model: str) -> bool`

True si el modelo puede intentar (cerrado o probe half-open).

**Parámetros:**

- `model`: Id del modelo.

**Retorna:** False si el circuito esta abierto (dentro del cooldown) o si ya

**Retorna:** hay un probe en vuelo para ese modelo.

### `is\_open(model: str) -> bool`

True si el circuito del modelo esta abierto ahora.

**Parámetros:**

- `model`: Id del modelo.

**Retorna:** True si hay ventana de cooldown activa (sin contar probes).

### `record\_success(model: str) -> None`

Cierra el circuito del modelo (resetea fallos y probes).

**Parámetros:**

- `model`: Id del modelo que triunfo.

### `record\_failure(model: str) -> None`

Suma un fallo; abre el circuito al llegar al umbral.

**Parámetros:**

- `model`: Id del modelo que fallo.

## `RequestGovernor`

Serializa + presupuesta + protege la inferencia local (thread-safe).

### `acquire(timeout: float \| None = None) -> bool`

Toma el slot de inferencia (max-1 local a la vez).

**Parámetros:**

- `timeout`: Espera maxima en segundos (None = default del governor).

**Retorna:** True si obtuvo el slot; False si vencio el timeout.

### `release() -> None`

Libera el slot de inferencia (siempre parear con ``acquire``).

### `slot(timeout: float \| None = None) -> Iterator[bool]`

Context manager del slot: ``with gov.slot() as ok: ...``.

**Parámetros:**

- `timeout`: Espera maxima en segundos (None = default).

### `allow(model: str) -> bool`

True si el circuito del modelo deja intentar (ver CircuitBreaker).

**Parámetros:**

- `model`: Id del modelo.

**Retorna:** False si el modelo esta en cooldown o con probe en vuelo.

### `record\_success(model: str) -> None`

Registra exito del modelo (cierra su circuito).

**Parámetros:**

- `model`: Id del modelo que triunfo.

### `record\_failure(model: str) -> None`

Registra fallo del modelo (puede abrir su circuito).

**Parámetros:**

- `model`: Id del modelo que fallo.

### `admit(prompt\_tokens: int, model\_ctx: int, free\_vram\_mb: int \| None, model\_footprint\_mb: int, \*, reserved\_tokens: int = DEFAULT\_RESERVED\_TOKENS, unloadable\_mb: int = 0) -> tuple[bool, str]`

Decide fail-fast si el request puede intentar en local.

**Parámetros:**

- `prompt\_tokens`: Tokens estimados del prompt (>= 0).
- `model\_ctx`: Ventana del modelo en tokens (> 0).
- `free\_vram\_mb`: VRAM libre (None = desconocida -> se permite).
- `model\_footprint\_mb`: VRAM estimada del modelo en MB.
- `reserved\_tokens`: Reserva de respuesta dentro de la ventana.
- `unloadable\_mb`: VRAM liberable descargando residentes.

**Retorna:** (True, motivo-ok) si puede intentar; (False, "WHAT... accionable

**Retorna:** + NO reintentar") si debe derivar a cloud.

### `get\_default\_governor() -> RequestGovernor`

Devuelve el governor global compartido (creacion thread-safe).

**Retorna:** El ``RequestGovernor`` singleton del proceso.
