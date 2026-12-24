<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.eval_rag`

eval\_rag — Evaluaciones de la capa RAG (recall, faithfulness).

### `eval\_rag\_recall() -> list[EvalResult]`

Mide la capacidad de recuperacion (recall) del sistema RAG.

**Retorna:** List[EvalResult] con recall@k para cada k evaluado.

**Lanza:**

- `RuntimeError`: Si la generacion de consultas simuladas falla.

### `eval\_rag\_faithfulness() -> list[EvalResult]`

Mide la fidelidad de las respuestas del LLM al contexto recuperado.

**Retorna:** List[EvalResult] con la metrica de faithfulness global y por nivel.

**Lanza:**

- `ValueError`: Si los parametros de simulacion son inconsistentes.
