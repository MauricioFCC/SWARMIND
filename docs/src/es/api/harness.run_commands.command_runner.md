<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.run_commands.command_runner`

Ejecucion de comandos con eventos start/end/error en el bus.

### `run\_with\_events(cmd: str, harness\_root: Path \| None, kwargs: dict[str, Any], bus: Any, trace\_id: str, \*, resolve\_fn: Callable[[str, Path \| None, dict[str, Any]], Any], emit\_fn: Callable[..., None]) -> Any`

Ejecuta el comando emitiendo eventos de inicio/fin/error al bus.
