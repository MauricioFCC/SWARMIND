<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.write_ahead_log`

Write-Ahead Log — Resiliencia ante fallos con retry/cancelacion.

## `WALStatus(str, Enum)`

Estados posibles de una entrada en el Write-Ahead Log.

## `WALEntry`

Entrada individual del Write-Ahead Log.

### `to\_dict() -> dict[str, Any]`

Serializar entrada a dict (JSON-compatible).

## `WriteAheadLog`

Write-Ahead Log para operaciones multi-agente.

### `begin(operation\_type: str, payload: dict[str, Any], max\_retries: int = 3) -> WALEntry`

Iniciar una nueva operacion en el log.

### `execute(entry: WALEntry, fn: Callable[..., T], \*args: Any, \*\*kwargs: Any) -> T`

Ejecutar una funcion con respaldo del WAL.

### `cancel(operation\_id: str) -> bool`

Cancelar una operacion pendiente.

### `recover\_pending() -> list[WALEntry]`

Recuperar operaciones pendientes (para recovery tras crash).

### `get\_status(operation\_id: str) -> WALStatus \| None`

Obtener estado de una operacion.

### `load\_from\_disk() -> int`

Cargar entradas desde disco (para recovery).
