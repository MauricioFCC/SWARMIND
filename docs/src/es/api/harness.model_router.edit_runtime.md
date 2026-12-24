<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.edit_runtime`

Runtime SSOT del tier frugal de edits (spec ``model-free-edits.md``).

## `RuntimeEditTier`

Estado seteable del tier frugal (inmutable, sin Any).

## `EditLadder`

Cadena ordenada de candidatos: UNA lista determinista (N9).

### `model\_id\_is\_valid(model\_id: str) -> bool`

True si un ``provider/model`` esta bien formado (sin espacios).

### `yaml\_parts(path: str \| None = None) -> tuple[dict[str, Any], dict[str, Any]]`

Defaults y ladder del SSOT (memoized; override por test).

### `frugal\_enabled(env: Mapping[str, str] \| None = None, yaml\_path: str \| None = None) -> bool`

Env `SWARMIND\_FRUGAL\_ROUTING` > yaml > default ``True`` (ahorro GANADO).

### `resolve\_edit\_ladder(env: Mapping[str, str] \| None = None, yaml\_path: str \| None = None) -> EditLadder`

Candidates frugal en orden: gratis primero, pago despues (N9).

### `resolve\_edits\_model(env=None, yaml\_path: str \| None = None) -> str`

Compat de SSOT: primer id valido de la escalera (gratis > pago).

### `resolve\_edit\_tier(env=None, yaml\_path: str \| None = None) -> RuntimeEditTier`

Fachada frozen del tier completo (ladder+agent+cmd+flag).

### `frugal\_dispatch\_model(task\_text: str, \*, is\_deep\_task: bool, env: Mapping[str, str] \| None = None, yaml\_path: str \| None = None) -> str`

Id frugal para ``task\_text``; ``""`` si no aplica (N9).
