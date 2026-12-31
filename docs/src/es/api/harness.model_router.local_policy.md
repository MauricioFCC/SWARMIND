<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.local_policy`

local\_policy.py — Politica local-first config-driven, sin hardcode (ADR-0084).

## `LocalPolicy`

Politica local-first (inmutable).

### `load\_local\_policy(yaml\_path: str \| Path) -> LocalPolicy`

Carga la politica desde YAML + entorno (sin hardcode).

**Parámetros:**

- `yaml\_path`: Ruta del YAML (si no existe, solo defaults+env).

**Retorna:** LocalPolicy validada.
