<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.ollama_tiers`

OllamaTierRouter — Delegación por capacidad a modelos locales (4 tiers + coding).

## `OllamaTierRouter`

Enrutador de delegación por capacidad a modelos Ollama locales.

### `load\_from\_yaml(path: Path \| str) -> OllamaTierRouter`

Carga tiers y cliente desde un YAML (ver .opencode/config/ollama\_models.yaml).

**Parámetros:**

- `path`: Ruta al YAML con formato 'ollama: {base\_url, timeout, tiers}'.

**Retorna:** OllamaTierRouter con cliente (base\_url/timeout) y specs del YAML;

**Retorna:** defaults si el YAML no existe, falta el bloque o falta un tier.

**Lanza:**

- `TypeError`: si la raíz del YAML no es dict o 'ollama' no es dict.

### `model\_for(tier: CapabilityTier) -> str`

Devuelve el nombre del modelo Ollama para un tier.

**Parámetros:**

- `tier`: Tier de capacidad.

**Retorna:** Nombre del modelo (ej. "llama3.2:3b").

**Lanza:**

- `KeyError`: si el tier no está configurado en este router.

### `keep\_alive\_for(tier: CapabilityTier) -> str`

Devuelve el keep\_alive del tier (del YAML; default "5m").

**Parámetros:**

- `tier`: Tier de capacidad.

**Retorna:** keep\_alive ("5m", "0", ...) o "5m" si el tier no existe.

### `tier\_for\_task(task: str) -> CapabilityTier \| None`

Clasifica una tarea por capacidad usando keywords (sin LLM).

**Parámetros:**

- `task`: Descripción de la tarea (case-insensitive).

**Retorna:** CapabilityTier del tier local delegado, o None si la tarea es

**Retorna:** FRONTIER\_ONLY (diseño/arquitectura/planning/síntesis/razonamiento/

**Retorna:** security audit/code review) y debe ir a cloud.

### `task\_uses\_local(task: str) -> bool`

Indica si la tarea se puede delegar a un modelo local.

**Parámetros:**

- `task`: Descripción de la tarea.

**Retorna:** True si el tier local es suficiente; False si requiere frontier.

### `ensure\_models() -> dict[CapabilityTier, bool]`

Garantiza que los modelos de cada tier estén disponibles en Ollama.

**Retorna:** Dict tier -> True si el modelo está (o quedó) disponible.

### `warm\_all() -> dict[CapabilityTier, bool]`

Precarga los modelos de todos los tiers en RAM (client.warm).

**Retorna:** Dict tier -> True si el warm terminó sin excepción (o todo False

**Retorna:** si Ollama no está disponible).

### `unload\_all() -> dict[CapabilityTier, bool]`

Descarga los modelos de todos los tiers de la RAM (client.unload).

**Retorna:** Dict tier -> True si el unload terminó sin excepción (o todo False

**Retorna:** si Ollama no está disponible).

### `loaded\_tiers() -> dict[CapabilityTier, bool]`

Indica qué tiers tienen su modelo cargado en RAM.

**Retorna:** Dict tier -> True si el modelo está en client.loaded\_models()

**Retorna:** (o todo False si Ollama no está disponible).
