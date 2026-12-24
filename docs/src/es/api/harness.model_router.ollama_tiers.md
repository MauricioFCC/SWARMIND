<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.ollama_tiers`

OllamaTierRouter — Delegación por capacidad a modelos locales (4 tiers + coding).

## `OllamaTierRouter`

Enrutador de delegación por capacidad a modelos Ollama locales.

### `load\_from\_yaml(path: Path \| str) -> OllamaTierRouter`

Carga tiers y cliente desde un YAML (ver .opencode/config/ollama\_models.yaml).

### `model\_for(tier: CapabilityTier) -> str`

Devuelve el nombre del modelo Ollama para un tier.

### `keep\_alive\_for(tier: CapabilityTier) -> str`

Devuelve el keep\_alive del tier (del YAML; default "5m").

### `tier\_for\_task(task: str) -> CapabilityTier \| None`

Clasifica una tarea por capacidad usando keywords (sin LLM).

### `task\_uses\_local(task: str) -> bool`

Indica si la tarea se puede delegar a un modelo local.

### `ensure\_models() -> dict[CapabilityTier, bool]`

Garantiza que los modelos de cada tier estén disponibles en Ollama.

### `warm\_all() -> dict[CapabilityTier, bool]`

Precarga los modelos de todos los tiers en RAM (client.warm).

### `unload\_all() -> dict[CapabilityTier, bool]`

Descarga los modelos de todos los tiers de la RAM (client.unload).

### `loaded\_tiers() -> dict[CapabilityTier, bool]`

Indica qué tiers tienen su modelo cargado en RAM.
