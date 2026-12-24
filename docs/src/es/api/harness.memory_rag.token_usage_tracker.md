<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.token_usage_tracker`

TokenUsageTracker — Medicion de tokens por agente/llamada (ADR-0041 H2).

## `TokenUsageTracker`

Medidor de tokens por agente con agregacion, alertas y export.

### `record(usage: UsageRecord) -> None`

Registra una llamada LLM; descarta la mas antigua si se excede max\_records.

**Parámetros:**

- `usage`: Registro de uso de tokens a almacenar.

### `record\_from\_provider(agent: str, model: str, provider\_usage: dict[str, int]) -> None`

Registra uso directamente desde un dict de usage del provider.

**Parámetros:**

- `agent`: Identificador del agente.
- `model`: Modelo LLM usado.
- `provider\_usage`: Dict de usage con claves del proveedor.

**Lanza:**

- `ValueError`: Si ``agent`` esta vacio.

### `usage\_by\_agent() -> dict[str, AgentUsageSummary]`

Agrega el uso de tokens por agente.

**Retorna:** Dict {agente: AgentUsageSummary} con calls, totales y cache hits.

### `total\_tokens() -> int`

Total global de tokens consumidos (todos los registros).

### `top\_consumers(n: int = 5) -> tuple[AgentUsageSummary, ...]`

Retorna los top N agentes por total de tokens (descendente).

**Parámetros:**

- `n`: Cantidad maxima de resultados.

**Retorna:** Tuple de ``AgentUsageSummary`` ordenada por total\_tokens desc.

### `cache\_hit\_ratio(agent: str \| None = None) -> float`

Ratio de cache: cache\_read / (input + cache\_read) en [0, 1].

**Parámetros:**

- `agent`: Si se especifica, limita al calculo del agente; si es
None, calcula el ratio global.

**Retorna:** Ratio en [0.0, 1.0]; 0.0 si no hay datos o denominador 0.

### `cache\_health(min\_input\_tokens: int = CACHE\_HEALTH\_MIN\_INPUT) -> tuple[CacheHealth, ...]`

Diagnostica la salud de cache de prompt por agente.

**Parámetros:**

- `min\_input\_tokens`: Volumen minimo para diagnosticar.

**Retorna:** Tuple de CacheHealth (uno por agente con registros).

### `pressure(budget\_tokens: int) -> float`

Presion de contexto: tokens usados / presupuesto (determinista).

**Parámetros:**

- `budget\_tokens`: Presupuesto total de tokens (> 0).

**Retorna:** Ratio en [0.0, +inf) (puede exceder 1.0 = overflow).

**Lanza:**

- `ValueError`: Si budget\_tokens <= 0 (WHAT+WHY+WHERE).

### `model\_efficiency\_report() -> tuple[ModelEfficiencyEntry, ...]`

Eficiencia por modelo: tokens promedio por llamada (desc).

**Retorna:** Tuple de ModelEfficiencyEntry ordenado por avg\_total\_tokens desc.

### `alerts(budgets: dict[str, int]) -> tuple[str, ...]`

Genera alertas para agentes que superan el umbral de su budget.

**Parámetros:**

- `budgets`: Dict {agente: presupuesto en tokens}.

**Retorna:** Tuple de mensajes de alerta; vacio si no hay agentes sobre el umbral.

### `export() -> dict[str, Any]`

Snapshot serializable para telemetria/dashboard.

**Retorna:** Dict plano con max\_records, record\_count, total\_tokens y agentes

**Retorna:** agregados (JSON-serializable).
