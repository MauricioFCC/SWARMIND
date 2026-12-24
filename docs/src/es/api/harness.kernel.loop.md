<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.kernel.loop`

Loop de dispatch determinista del kernel (single-thread, FIFO, sin spawn).

## `UnregisteredKindError(LookupError)`

No hay handler registrado para el ``kind`` del mensaje.

## `KernelStats`

Contadores del kernel (telemetría de dispatch y errores).

## `KernelLoop`

Kernel de mensajes determinista (single-loop).

### `register(kind: str, handler: Handler) -> None`

Registra (o reemplaza) el handler de un tipo de mensaje.

**Parámetros:**

- `kind`: Tipo de mensaje.
- `handler`: Callable ``(payload, envelope) -> Any``.

**Lanza:**

- `ValueError`: Si ``kind`` está vacío o ``handler`` no es callable.

### `submit(kind: str, payload: Mapping[str, Any] \| None = None, \*, trace\_id: str = '', source: str = '') -> MessageEnvelope`

Registra el mensaje en el log y lo encola (devuelve el envelope).

**Parámetros:**

- `kind`: Tipo de mensaje.
- `payload`: Datos del mensaje.
- `trace\_id`: Correlación req/resp.
- `source`: Origen lógico.

**Lanza:**

- `MailboxFullError`: Si la cola está llena (backpressure).

### `step() -> MessageEnvelope \| None`

Despacha \*\*un\*\* mensaje (FIFO) y devuelve su envelope.

### `run(max\_messages: int \| None = None) -> int`

Despacha mensajes hasta vaciar el buzón o alcanzar el límite.

**Parámetros:**

- `max\_messages`: Máximo de mensajes a procesar (``None`` = todos).

**Retorna:** Número de mensajes despachados en esta pasada (0 si el buzón está

**Retorna:** vacío).
