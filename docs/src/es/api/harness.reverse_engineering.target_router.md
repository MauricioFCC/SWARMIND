<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.reverse_engineering.target_router`

target\_router.py — enruta un target de RE a la herramienta correcta (REA).

## `ReRoute`

Decision de enrutamiento REA para un target.

### `to\_dict() -> dict[str, object]`

Serializa la decision a un dict plano (JSON-friendly).

### `detect\_target\_type(target: str, sample: bytes \| None = None, hint: str \| None = None) -> tuple[str, float, str]`

Detecta el tipo de target por URL, extension y magic bytes.

### `route(target: str, \*, authorized: bool, hint: str \| None = None, sample: bytes \| None = None, env: Mapping[str, str] \| None = None) -> ReRoute`

Enruta un target a la herramienta RE correcta (con guardrail etico).
