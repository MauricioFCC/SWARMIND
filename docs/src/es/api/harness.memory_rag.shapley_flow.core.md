<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.shapley_flow.core`

Clase principal ``ShapleyFlow`` para el paquete homonimo.

## `ShapleyFlow(\_FeatureExtractionMixin, \_ShapleyComputationMixin, \_HamiltonAllocationMixin)`

Asignacion de tokens basada en Shapley Value.

### `allocate(sections: dict[str, str], total\_budget: int) -> list[ShapleyAllocation]`

Distribuye el presupuesto de tokens entre secciones del prompt.

**Lanza:**

- `ValueError`: Si sections esta vacio, total\_budget < 64 o una
seccion tiene menos de MIN\_SECTION\_TOKENS tokens.

### `get\_stats() -> dict[str, Any]`

Retorna estadisticas de uso del ShapleyFlow.

**Retorna:** Diccionario con: total\_allocations, total\_sections\_processed,

**Retorna:** last\_allocation\_timestamp, y configuracion actual.

### `get\_last\_allocation() -> dict[str, Any] \| None`

Retorna la ultima asignacion realizada (para depuracion).

**Retorna:** Copia del diccionario de la ultima asignacion, o None si

**Retorna:** aun no se ha ejecutado ninguna.

### `create\_shapley\_flow(approximate\_threshold: int = 10, num\_permutations: int = 1000) -> ShapleyFlow`

Crea una instancia de ShapleyFlow con configuracion estandar.

**Parámetros:**

- `approximate\_threshold`: Umbral para modo aproximado.
Default: 10.
- `num\_permutations`: Permutaciones Monte Carlo.
Default: 1000.

**Retorna:** Instancia configurada de ``ShapleyFlow``.
