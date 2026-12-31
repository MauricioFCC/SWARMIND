<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.provider_health.stats`

Metricas y estadisticas de proveedores (mixin de funciones).

### `get\_stats(self) -> dict[str, Any]`

Retorna estadisticas completas de todos los proveedores.

**Retorna:** Diccionario con metricas por proveedor, incluyendo estado,

**Retorna:** latencias, costos, tasas de error y conteo de requests.

### `get\_provider\_stats(self, name: str) -> dict[str, Any] \| None`

Retorna estadisticas detalladas de un proveedor especifico.

**Parámetros:**

- `name`: Nombre del proveedor.

**Retorna:** Diccionario con metricas del proveedor o None si no existe.
