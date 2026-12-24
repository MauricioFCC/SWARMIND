<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.eval_agent`

eval\_agent — Evaluaciones de la capa Agent (completion, tool\_usage).

### `eval\_agent\_completion() -> list[EvalResult]`

Mide la tasa de finalizacion exitosa de tareas del agente.

**Retorna:** List[EvalResult] con la tasa de completion global y por

**Retorna:** nivel de complejidad.

**Lanza:**

- `RuntimeError`: Si la simulacion de tareas falla.

### `eval\_agent\_tool\_usage() -> list[EvalResult]`

Mide la correccion en el uso de herramientas por parte del agente.

**Retorna:** List[EvalResult] con la tasa de uso correcto global y por dimension.

**Lanza:**

- `ValueError`: Si las herramientas configuradas tienen parametros invalidos.
