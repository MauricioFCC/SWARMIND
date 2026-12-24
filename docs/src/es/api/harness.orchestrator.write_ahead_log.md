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

**Parámetros:**

- `operation\_type`: Tipo de operacion.
- `payload`: Datos de la operacion.
- `max\_retries`: Maximo de reintentos.

**Retorna:** La entrada creada.

### `execute(entry: WALEntry, fn: Callable[..., T], \*args: Any, \*\*kwargs: Any) -> T`

Ejecutar una funcion con respaldo del WAL.

**Parámetros:**

- `entry`: Entrada del WAL.
- `fn`: Funcion a ejecutar.
- `\*args`: Argumentos posicionales para fn.
- `\*\*kwargs`: Argumentos nominales para fn.

**Retorna:** Resultado de la funcion.

**Lanza:**

- `RuntimeError`: Si se agotan los reintentos.

### `cancel(operation\_id: str) -> bool`

Cancelar una operacion pendiente.

**Parámetros:**

- `operation\_id`: ID de la operacion a cancelar.

**Retorna:** True si se cancelo, False si no existia.

### `recover\_pending() -> list[WALEntry]`

Recuperar operaciones pendientes (para recovery tras crash).

**Retorna:** Lista de entradas pendientes.

### `get\_status(operation\_id: str) -> WALStatus \| None`

Obtener estado de una operacion.

**Parámetros:**

- `operation\_id`: ID de la operacion.

**Retorna:** Estado de la operacion o None si no existe.

### `load\_from\_disk() -> int`

Cargar entradas desde disco (para recovery).

**Retorna:** Numero de entradas cargadas.
