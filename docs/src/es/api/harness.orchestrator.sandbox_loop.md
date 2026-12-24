<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.sandbox_loop`

Sandbox Loop Autonomo — Quality Gate - Sandbox Loop

## `SandboxLoop`

Bucle autonomo de calidad para codigo generado por agentes.

### `execute\_cycle(task\_description: str, code: str, test\_command: str = \_DEFAULT\_TEST\_COMMAND, task\_id: str \| None = None, channel: str = \_DEFAULT\_CHANNEL) -> tuple[bool, SandboxResult]`

Ejecuta un ciclo completo del sandbox.

### `run\_autonomous(task\_id: str, code: str = '', test\_command: str = \_DEFAULT\_TEST\_COMMAND, max\_iterations: int = \_DEFAULT\_MAX\_ITERATIONS, channel: str = \_DEFAULT\_CHANNEL) -> tuple[bool, SandboxResult \| None]`

Bucle autonomo completo hasta exito o escalacion.

**Retorna:** Tupla (exito, ultimo resultado); True si los tests pasaron.

### `get\_status(task\_id: str) -> dict[str, Any]`

Retorna el estado actual del sandbox para una tarea.

**Parámetros:**

- `task\_id`: ID de la tarea.

**Retorna:** Dict con: error\_count, circuit\_breaker\_open, ultimo\_mensaje.
