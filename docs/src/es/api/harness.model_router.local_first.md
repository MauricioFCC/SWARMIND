<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.local_first`

local\_first.py — Politica local-first + cloud como oraculo/fallback.

## `LocalFirstPolicy`

Politica local-first (inmutable) con cloud como oraculo/fallback.

### `from\_env() -> LocalFirstPolicy`

Construye la politica desde el entorno (defaults seguros).

**Retorna:** LocalFirstPolicy con los overrides presentes.

**Lanza:**

- `ValueError`: Si ``max\_parallel`` del entorno es menor que 1.

### `should\_use\_local(\*, backend\_available: bool, force\_cloud: bool) -> bool`

Decide si corresponde ejecutar en local.

**Parámetros:**

- `backend\_available`: True si el backend local responde (is\_up).
- `force\_cloud`: True si el usuario forzo cloud (--force-cloud).

**Retorna:** True solo si la politica esta activa, no se forzo cloud y el

**Retorna:** backend local esta disponible; False en cualquier otro caso.
