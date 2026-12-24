<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.memory_heat`

Politica de calor y eviccion de memoria (STM/MTM/LTM, MemoryOS 2025).

## `HeatPolicy`

Umbrales de segmentacion y eviccion de memoria.

### `half\_life\_for(collection: str) -> float`

Vida media efectiva de una coleccion.

## `HeatReport`

Resultado de aplicar la politica de calor a una coleccion.

### `heat\_score(access\_count: int, last\_accessed: Any, now: dt.datetime, half\_life\_days: float) -> float`

Popularidad ponderada por recencia.

### `segment\_for(age\_days: float, policy: HeatPolicy) -> str`

Clasifica una entrada en STM/MTM/LTM por antiguedad.

### `plan\_eviction(entries: list[dict[str, Any]], policy: HeatPolicy, now: dt.datetime \| None = None, collection: str = '') -> list[str]`

Selecciona ids frios y antiguos para marcar como evadidos.

### `apply\_heat\_policy(store: Any, collection: str, policy: HeatPolicy \| None = None, now: dt.datetime \| None = None) -> HeatReport`

Marca el score/segmento y evacua lo frio de una coleccion.
