<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.local_models_validation`

Carga y validacion de la SSOT de modelos locales.

### `load\_config(path: Path = SSOT\_PATH) -> LocalModelsConfig`

Carga y valida la SSOT desde disco.

### `validate\_config(raw: Mapping[str, Any]) -> LocalModelsConfig`

Construye y valida la config desde el mapping crudo de la SSOT.

### `footprint\_mb(model\_id: str) -> int \| None`

Huella VRAM estimada de un modelo (fleet\_manifest o fallback).
