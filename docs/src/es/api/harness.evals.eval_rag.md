<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.eval_rag`

eval\_rag — Evaluaciones de la capa RAG (recall, faithfulness).

### `eval\_rag\_recall() -> list[EvalResult]`

Mide la capacidad de recuperacion (recall) del sistema RAG.

### `eval\_rag\_faithfulness() -> list[EvalResult]`

Mide la fidelidad de las respuestas del LLM al contexto recuperado.
