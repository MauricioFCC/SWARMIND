<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.agent_bus.kernel_bus`

Bus determinista del orchestrator sobre el kernel event-driven.

## `KernelBusError(AgentBusError)`

Error del bus determinista (handler/tipo no registrado).

## `KernelBus`

Bus publish/subscribe determinista (single-loop, FIFO).

### `subscribe(kind: str, handler: Any) -> None`

Registra el handler de un tipo de evento.

**Parámetros:**

- `kind`: Tipo de evento (p. ej. ``task.completed``).
- `handler`: Callable ``(payload, envelope) -> Any``.

**Lanza:**

- `KernelBusError`: Si el handler no es invocable.

### `publish(kind: str, payload: Mapping[str, Any] \| None = None, \*, trace\_id: str = '', source: str = '', drain: bool = True) -> MessageEnvelope`

Publica un evento y (por defecto) lo despacha de inmediato.

**Parámetros:**

- `kind`: Tipo de evento.
- `payload`: Datos del evento (se congelan en el envelope).
- `trace\_id`: Correlación req/resp entre eventos relacionados.
- `source`: Origen lógico del evento.
- `drain`: Si True, procesa la cola antes de retornar (determinista).

**Retorna:** Envelope aceptado, con ``seq`` asignada.

**Lanza:**

- `KernelBusError`: Si el buzón está lleno (backpressure).

### `drain() -> int`

Despacha todos los eventos pendientes en orden FIFO.

**Retorna:** Número de eventos despachados.

**Lanza:**

- `KernelBusError`: Si ``fail\_fast`` y un handler falla o no existe.

### `replay() -> list[dict[str, Any]]`

Representación serializable del event log (contrato de replay).

### `pending() -> int`

Número de eventos encolados sin despachar.
