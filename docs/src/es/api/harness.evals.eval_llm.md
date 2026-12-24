<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.eval_llm`

eval\_llm — Evaluaciones de la capa LLM (accuracy, latency, cost).

### `eval\_llm\_accuracy() -> list[EvalResult]`

Evalua la exactitud (accuracy) del LLM en respuestas simuladas.

### `eval\_llm\_latency() -> list[EvalResult]`

Mide los percentiles de latencia P50, P95 y P99 del LLM.

### `eval\_llm\_cost() -> list[EvalResult]`

Estima el costo por token de distintos modelos del LLM.
