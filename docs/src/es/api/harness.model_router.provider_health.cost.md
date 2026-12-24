<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.provider_health.cost`

Cost tracking y budget control (mixin de funciones).

### `get\_total\_cost(self, provider: str \| None = None) -> float`

Retorna el costo total acumulado en USD.

### `set\_budget(self, project: str, limit: float, alert\_threshold: float = 0.8) -> None`

Establece un presupuesto maximo para un proyecto.

### `check\_budget(self, project: str) -> tuple[float, float, bool]`

Verifica el estado del presupuesto de un proyecto.
