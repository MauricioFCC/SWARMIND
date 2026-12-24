<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.eval_llm`

eval\_llm — Evaluaciones de la capa LLM (accuracy, latency, cost).

### `eval\_llm\_accuracy() -> list[EvalResult]`

Evalua la exactitud (accuracy) del LLM en respuestas simuladas.

**Retorna:** List[EvalResult] con un resultado de accuracy global y uno por

**Retorna:** variante de prompt si hay diferencias significativas.

**Lanza:**

- `RuntimeError`: Si el generador aleatorio falla al producir valores.

### `eval\_llm\_latency() -> list[EvalResult]`

Mide los percentiles de latencia P50, P95 y P99 del LLM.

**Retorna:** List[EvalResult] con tres resultados: P50, P95 y P99 en segundos.

**Lanza:**

- `RuntimeError`: Si no se pueden calcular los percentiles.

### `eval\_llm\_cost() -> list[EvalResult]`

Estima el costo por token de distintos modelos del LLM.

**Retorna:** List[EvalResult] con el costo estimado por modelo y un promedio global.

**Lanza:**

- `ValueError`: Si los parametros de costo son invalidos.
