<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.token_usage_types`

Tipos y constantes de ``TokenUsageTracker`` (SP-18).

## `UsageRecord`

Registro de una llamada LLM con desglose de tokens.

### `total() -> int`

Total de tokens de la llamada (input+output+cache\_read+cache\_write).

### `summary() -> str`

Resumen legible del registro para logs/diagnostico.

## `ModelEfficiencyEntry`

Eficiencia de un modelo (tokens/llamada) para re-ponderar routing.

## `CacheHealth`

Salud de cache de prompt de un agente.

## `AgentUsageSummary`

Agregacion de uso de tokens para un agente.

### `summary() -> str`

Resumen legible del agregado para logs/diagnostico.
