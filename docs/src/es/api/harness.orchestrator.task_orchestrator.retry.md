<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.task_orchestrator.retry`

Decorador ``async\_retry`` — reintentos async con backoff exponencial.

### `async\_retry(max\_retries: int = 3, backoff: float = 1.0, exceptions: tuple = (Exception,)) -> Callable[[F], F]`

Reintenta operaciones async con backoff exponencial.
