<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.builtin_evals`

builtin\_evals — Evaluaciones incorporadas para las 7 capas del stack Swarmind.

### `eval\_vectordb\_recall() -> list[EvalResult]`

Evalua recall@k del indice vectorial.

### `eval\_vectordb\_latency() -> list[EvalResult]`

Mide latencia de busqueda en la base de datos vectorial.

### `eval\_mcp\_availability() -> list[EvalResult]`

Mide la disponibilidad de herramientas MCP.

### `eval\_guardrails\_detection() -> list[EvalResult]`

Mide la tasa de deteccion y falsos positivos de los guardrails.

### `eval\_integration\_e2e() -> list[EvalResult]`

Mide la latencia y tasa de exito de flujos end-to-end.
