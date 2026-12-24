<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.provider_health.cost`

Cost tracking y budget control (mixin de funciones).

### `get\_total\_cost(self, provider: str \| None = None) -> float`

Retorna el costo total acumulado en USD.

**Parámetros:**

- `provider`: Nombre del proveedor. Si es None, suma todos.

**Retorna:** Costo total en USD.

### `set\_budget(self, project: str, limit: float, alert\_threshold: float = 0.8) -> None`

Establece un presupuesto maximo para un proyecto.

**Parámetros:**

- `project`: Identificador del proyecto.
- `limit`: Limite maximo en USD.
- `alert\_threshold`: Fraccion del limite para emitir alerta (default 0.8).

**Lanza:**

- `ValueError`: Si limit <= 0 o alert\_threshold fuera de [0,1].

### `check\_budget(self, project: str) -> tuple[float, float, bool]`

Verifica el estado del presupuesto de un proyecto.

**Parámetros:**

- `project`: Identificador del proyecto.

**Retorna:** Tupla (spent, limit, exceeded) donde exceeded es True si

**Retorna:** spent >= limit.
