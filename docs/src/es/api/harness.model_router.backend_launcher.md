<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.backend_launcher`

backend\_launcher.py — arranque DETACHED y multiplataforma del backend local.

## `BackendLaunchError(RuntimeError)`

Error de lanzamiento del backend local (WHAT+WHY+WHERE en el mensaje).

### `detached\_kwargs() -> dict`

Argumentos de ``Popen`` para un proceso desacoplado y sin ventana.

**Retorna:** Dict de kwargs listo para pasar a ``subprocess.Popen``.

### `spawn\_detached(command: list[str], cwd: str \| None = None, log\_path: Path \| None = None) -> None`

Lanza ``command`` desacoplado y SILENCIOSO (sin ventanas ni consola).

**Parámetros:**

- `command`: Lista de argumentos (argv) a ejecutar.
- `cwd`: Directorio de trabajo del proceso (None = el actual).
- `log\_path`: Archivo donde anexar stdout/stderr (None = descartar).

**Lanza:**

- `BackendLaunchError`: Si el SO impide lanzar el proceso (``OSError``).

### `build\_launch\_command(config: BackendConfig) -> list[str]`

Comando de arranque del backend: binario directo o launcher (fallback).

**Parámetros:**

- `config`: Configuracion resuelta del backend local.

**Retorna:** argv listo para ``subprocess.Popen``.

**Lanza:**

- `BackendLaunchError`: Si no existe ni el binario ni el launcher.
