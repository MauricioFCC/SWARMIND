<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.fleet_manifest`

fleet\_manifest.py — SSOT de la flota local (ADR-0101).

## `FleetModel`

Hechos medidos de un modelo de la flota local.

### `model\_entry(model: str) -> FleetModel \| None`

Resuelve un nombre/tag de modelo a su entrada de flota.

**Parámetros:**

- `model`: Nombre/tag de Ollama (canonico o variante local).

**Retorna:** La entrada de flota, o None si el modelo no pertenece a la flota.

### `tier\_entry(tier: str) -> FleetModel \| None`

Entrada de flota para un tier de capacidad.

**Parámetros:**

- `tier`: Nombre del tier ("fast", "quality", ...).

**Retorna:** La entrada del tier, o None si no existe.
