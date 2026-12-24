<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.options_fingerprint`

options\_fingerprint.py — Fingerprint canonico de opciones de generacion.

## `GenerationOptions`

Opciones inmutables para una llamada de generacion.

### `options\_fingerprint(options: GenerationOptions) -> str`

Calcula el fingerprint SHA-256 de un conjunto de opciones.

### `deterministic\_options(model: str, num\_ctx: int, \*\*kw: object) -> GenerationOptions`

Construye opciones deterministas (temperatura 0 y semilla fija).

### `should\_be\_deterministic(kind: str) -> bool`

Indica si un tipo de salida exige generacion determinista.
