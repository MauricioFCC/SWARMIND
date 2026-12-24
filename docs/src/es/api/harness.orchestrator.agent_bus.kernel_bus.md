<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.agent_bus.kernel_bus`

Bus determinista del orchestrator sobre el kernel event-driven.

## `KernelBusError(AgentBusError)`

Error del bus determinista (handler/tipo no registrado).

## `KernelBus`

Bus publish/subscribe determinista (single-loop, FIFO).

### `subscribe(kind: str, handler: Any) -> None`

Registra el handler de un tipo de evento.

### `publish(kind: str, payload: Mapping[str, Any] \| None = None, \*, trace\_id: str = '', source: str = '', drain: bool = True) -> MessageEnvelope`

Publica un evento y (por defecto) lo despacha de inmediato.

### `drain() -> int`

Despacha todos los eventos pendientes en orden FIFO.

### `replay() -> list[dict[str, Any]]`

Representación serializable del event log (contrato de replay).

### `pending() -> int`

Número de eventos encolados sin despachar.
