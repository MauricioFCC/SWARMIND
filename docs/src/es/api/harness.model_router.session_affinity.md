<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.session_affinity`

session\_affinity.py — Routing sticky por sesion (ADR-0073, patron SAAR).

### `should\_switch\_on\_cache\_health(cache\_hit\_rate: float, min\_hit\_rate: float = CACHE\_HEALTH\_MIN\_HIT\_RATE) -> bool`

¿Romper la afinidad y cambiar de modelo por cache roto (ADR fr-0001)?

**Parámetros:**

- `cache\_hit\_rate`: Hit-rate actual de cache (0.0-1.0).
- `min\_hit\_rate`: Umbral minimo aceptable (default 0.60).

**Retorna:** True si conviene cambiar de modelo.

## `AffinityConfig`

Config de afinidad de sesion.

## `AffinityResult`

Resultado de routing con afinidad.

## `SessionAffinityRouter`

Router sticky: 1 decision por sesion, TTL, switches evitados medidos.

### `route(session\_id: str, task: str) -> AffinityResult`

Enruta la tarea con afinidad de sesion.

**Parámetros:**

- `session\_id`: Identificador de sesion (no vacio).
- `task`: Texto de la tarea (no vacio).

**Retorna:** AffinityResult con tier y flag from\_cache.

**Lanza:**

- `ValueError`: Si session\_id/task vacios o tier desconocido
(WHAT+WHY+WHERE).
