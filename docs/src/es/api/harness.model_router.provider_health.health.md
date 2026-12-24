<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.provider_health.health`

Health checks periodicos y bajo demanda (mixin de funciones).

### `health\_check(self, provider: str \| None = None) -> bool`

Ejecuta health check sobre uno o todos los proveedores.

**Parámetros:**

- `provider`: Nombre del proveedor. Si es None, verifica todos.

**Retorna:** True si el/los proveedor(es) estan disponibles.

### `stop\_health\_checks(self) -> None`

Detiene el hilo de health checks periodicos.
