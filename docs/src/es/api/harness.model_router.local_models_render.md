<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.local_models_render`

Render de artefactos derivados de la SSOT de modelos locales.

### `render\_llama\_swap(config: LocalModelsConfig) -> str`

Renderiza el YAML de config de llama-swap desde la SSOT.

### `render\_opencode\_provider(config: LocalModelsConfig) -> dict[str, Any]`

Renderiza el cableado de provider/modelos de opencode (forma V2).

### `migrate\_opencode\_v1\_to\_v2(document: Mapping[str, Any]) -> dict[str, Any]`

Normaliza un documento de config de opencode de V1 a la forma nativa V2.

### `merge\_opencode\_document(existing: Mapping[str, Any], rendered: Mapping[str, Any]) -> dict[str, Any]`

Fusiona el render de opencode en un documento existente (forma V2).

### `dump\_opencode\_document(document: Mapping[str, Any]) -> str`

Serializa un documento de opencode a JSON estable (indent=2).
