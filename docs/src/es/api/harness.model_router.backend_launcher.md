<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.backend_launcher`

backend\_launcher.py — arranque DETACHED y multiplataforma del backend local.

## `BackendLaunchError(RuntimeError)`

Error de lanzamiento del backend local (WHAT+WHY+WHERE en el mensaje).

### `detached\_kwargs() -> dict`

Argumentos de ``Popen`` para un proceso desacoplado y sin ventana.

### `spawn\_detached(command: list[str], cwd: str \| None = None, log\_path: Path \| None = None) -> None`

Lanza ``command`` desacoplado y SILENCIOSO (sin ventanas ni consola).

### `build\_launch\_command(config: BackendConfig) -> list[str]`

Comando de arranque del backend: binario directo o launcher (fallback).
