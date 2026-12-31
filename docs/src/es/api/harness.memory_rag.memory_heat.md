<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.memory_heat`

Politica de calor y eviccion de memoria (STM/MTM/LTM, MemoryOS 2025).

## `HeatPolicy`

Umbrales de segmentacion y eviccion de memoria.

### `half\_life\_for(collection: str) -> float`

Vida media efectiva de una coleccion.

**Parámetros:**

- `collection`: Nombre de la coleccion.

**Retorna:** Vida media en dias (override por coleccion o global).

## `HeatReport`

Resultado de aplicar la politica de calor a una coleccion.

### `heat\_score(access\_count: int, last\_accessed: Any, now: dt.datetime, half\_life\_days: float) -> float`

Popularidad ponderada por recencia.

**Parámetros:**

- `access\_count`: Veces que la entrada fue recordada.
- `last\_accessed`: Timestamp ISO del ultimo uso.
- `now`: Instante de referencia (UTC aware).
- `half\_life\_days`: Vida media del decaimiento.

**Retorna:** Score >= 0 (0.0 si no hay datos utilizables).

### `segment\_for(age\_days: float, policy: HeatPolicy) -> str`

Clasifica una entrada en STM/MTM/LTM por antiguedad.

**Parámetros:**

- `age\_days`: Antiguedad en dias.
- `policy`: Politica de calor.

**Retorna:** ``stm``, ``mtm`` o ``ltm``.

### `plan\_eviction(entries: list[dict[str, Any]], policy: HeatPolicy, now: dt.datetime \| None = None, collection: str = '') -> list[str]`

Selecciona ids frios y antiguos para marcar como evadidos.

**Parámetros:**

- `entries`: Entradas normalizadas con ``id`` y ``metadata``.
- `policy`: Politica de calor.
- `now`: Instante de referencia (default UTC actual).
- `collection`: Coleccion evaluada (half-life por coleccion).

**Retorna:** Lista de ids a marcar.

### `apply\_heat\_policy(store: Any, collection: str, policy: HeatPolicy \| None = None, now: dt.datetime \| None = None) -> HeatReport`

Marca el score/segmento y evacua lo frio de una coleccion.

**Parámetros:**

- `store`: Store con ``entries`` y ``update\_records``.
- `collection`: Coleccion a evaluar.
- `policy`: Politica de calor (default ``HeatPolicy()``).
- `now`: Instante de referencia.

**Retorna:** ``HeatReport`` con el resultado.
