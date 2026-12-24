<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.local_first`

local\_first.py — Politica local-first + cloud como oraculo/fallback.

## `LocalFirstPolicy`

Politica local-first (inmutable) con cloud como oraculo/fallback.

### `from\_env() -> LocalFirstPolicy`

Construye la politica desde el entorno (defaults seguros).

### `should\_use\_local(\*, backend\_available: bool, force\_cloud: bool) -> bool`

Decide si corresponde ejecutar en local.
