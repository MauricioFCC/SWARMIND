<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.shapley_flow.core`

Clase principal ``ShapleyFlow`` para el paquete homonimo.

## `ShapleyFlow(\_FeatureExtractionMixin, \_ShapleyComputationMixin, \_HamiltonAllocationMixin)`

Asignacion de tokens basada en Shapley Value.

### `allocate(sections: dict[str, str], total\_budget: int) -> list[ShapleyAllocation]`

Distribuye el presupuesto de tokens entre secciones del prompt.

### `get\_stats() -> dict[str, Any]`

Retorna estadisticas de uso del ShapleyFlow.

### `get\_last\_allocation() -> dict[str, Any] \| None`

Retorna la ultima asignacion realizada (para depuracion).

### `create\_shapley\_flow(approximate\_threshold: int = 10, num\_permutations: int = 1000) -> ShapleyFlow`

Crea una instancia de ShapleyFlow con configuracion estandar.
