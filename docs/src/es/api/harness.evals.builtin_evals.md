<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.builtin_evals`

builtin\_evals — Evaluaciones incorporadas para las 7 capas del stack Swarmind.

### `eval\_vectordb\_recall() -> list[EvalResult]`

Evalua recall@k del indice vectorial.

**Retorna:** List[EvalResult] con recall@k para k=5 y k=10.

### `eval\_vectordb\_latency() -> list[EvalResult]`

Mide latencia de busqueda en la base de datos vectorial.

**Retorna:** List[EvalResult] con latencia promedio por tamano de indice.

### `eval\_mcp\_availability() -> list[EvalResult]`

Mide la disponibilidad de herramientas MCP.

**Retorna:** List[EvalResult] con disponibilidad por servidor y global.

### `eval\_guardrails\_detection() -> list[EvalResult]`

Mide la tasa de deteccion y falsos positivos de los guardrails.

**Retorna:** List[EvalResult] con detection\_rate y false\_positive\_rate.

### `eval\_integration\_e2e() -> list[EvalResult]`

Mide la latencia y tasa de exito de flujos end-to-end.

**Retorna:** List[EvalResult] con latencia total y tasa de exito.
