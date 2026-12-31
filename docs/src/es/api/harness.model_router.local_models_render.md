<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.local_models_render`

Render de artefactos derivados de la SSOT de modelos locales.

### `render\_llama\_swap(config: LocalModelsConfig) -> str`

Renderiza el YAML de config de llama-swap desde la SSOT.

**Parámetros:**

- `config`: SSOT validada.

**Retorna:** Texto YAML completo (terminado en salto de linea) para llama-swap.

### `render\_opencode\_provider(config: LocalModelsConfig) -> dict[str, Any]`

Renderiza el cableado de provider/modelos de opencode (forma V2).

**Parámetros:**

- `config`: SSOT validada.

**Retorna:** Dict con ``provider\_id``, ``base\_url``, ``models`` (solo los expuestos,

**Retorna:** forma nativa V2), ``model`` y ``agents`` (referencias resueltas; el

**Retorna:** modelo pequeno entra como ``title`` = ``agents.title.model`` V2, el

**Retorna:** reemplazo nativo del top-level ``small\_model``).

### `migrate\_opencode\_v1\_to\_v2(document: Mapping[str, Any]) -> dict[str, Any]`

Normaliza un documento de config de opencode de V1 a la forma nativa V2.

**Parámetros:**

- `document`: Documento de config (V1, V2 o mixto).

**Retorna:** Documento en forma V2 (copia nueva; no muta ``document``).

**Lanza:**

- `TypeError`: Si ``document`` no es un mapping.

### `merge\_opencode\_document(existing: Mapping[str, Any], rendered: Mapping[str, Any]) -> dict[str, Any]`

Fusiona el render de opencode en un documento existente (forma V2).

**Parámetros:**

- `existing`: Documento de config actual (vacio si no existe).
- `rendered`: Resultado de ``render\_opencode\_provider``.

**Retorna:** Documento fusionado en forma V2 (copia nueva; no muta ``existing``).

### `dump\_opencode\_document(document: Mapping[str, Any]) -> str`

Serializa un documento de opencode a JSON estable (indent=2).

**Parámetros:**

- `document`: Documento a serializar.

**Retorna:** Texto JSON terminado en salto de linea.
