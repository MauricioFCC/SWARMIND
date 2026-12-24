<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.golden_signals`

GoldenSignals — Golden Signals LLM para sistemas multi-agente (ADR-0034).

## `GoldenSignals`

Recolector de Golden Signals LLM.

### `record\_request(\*, latency\_ms: float, ttft\_ms: float, input\_tokens: int, output\_tokens: int, cache\_read\_tokens: int = 0, status: str = 'success', level: int = 0, agent: str = '') -> None`

Registra una llamada LLM con sus métricas.

### `percentiles(key: str = 'latency\_ms') -> dict`

Calcula percentiles por nearest-rank para una métrica.

### `total\_tokens() -> int`

Total de tokens (input + output) procesados.

### `cost\_per\_task() -> float`

Costo total acumulado de todas las requests.

### `avg\_cost\_per\_task() -> float`

Costo promedio por request (0 si no hay muestras).

### `cache\_hit\_rate() -> float`

Proporción de input servido desde cache (0..1).

### `repeated\_requests\_without\_cache() -> bool`

True si hay 2+ requests con input>0 y cache\_read==0 en todas.

### `failure\_spend\_ratio() -> float`

Proporción de tokens gastados en requests fallidas (0..1).

### `throughput\_tokens\_per\_sec() -> float`

Tokens por segundo agregados (span de la primera a última muestra).

### `errors\_count() -> int`

Cantidad de requests no exitosas.

### `snapshot() -> dict`

Export JSON-ready con todas las métricas agregadas.
