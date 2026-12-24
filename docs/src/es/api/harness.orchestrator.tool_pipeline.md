<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.tool_pipeline`

tool\_pipeline.py — Pipeline de ejecucion: pre->guards->approval->around->post (ADR-0098).

## `PipelineResult`

Resultado final inmutable del pipeline.

### `run\_tool\_pipeline(tool: Callable[..., Any], guards: list[Callable[..., str \| None]], approval\_fn: Callable[[], bool], timeout\_s: float = 60.0) -> PipelineResult`

Ejecuta el pipeline completo sobre un tool-call.

**Parámetros:**

- `tool`: Callable del tool (kwargs libres).
- `guards`: Lista de fns (kwargs) -> motivo str o None si pasa.
- `approval\_fn`: () -> True si el humano aprueba.
- `timeout\_s`: Reservado para around con timeout (documentado).

**Retorna:** PipelineResult (errores del tool capturados, nunca lanza).
