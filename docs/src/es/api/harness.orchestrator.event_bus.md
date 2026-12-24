<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.event_bus`

EventBus — Sistema Pub/Sub para comunicacion asincrona entre agentes.

## `EventPriority(Enum)`

Prioridad de eventos en el bus.

## `Event`

Evento en el bus Pub/Sub.

## `Subscription`

Suscripcion a un canal de eventos.

## `EventBus`

Bus de eventos Pub/Sub con canales tematicos y wildcards.

### `subscribe(channel: str, callback: Callable[[Event], None], agent\_id: str = '', filter\_fn: Callable[[Event], bool] \| None = None, max\_events: int = -1) -> str`

Suscribe un callback a un canal.

### `unsubscribe(sub\_id: str) -> bool`

Cancela una suscripcion.

### `publish(event: Event) -> int`

Publica un evento en el bus.

### `publish\_async(event: Event) -> asyncio.Task[int]`

Publica un evento de forma asincrona usando create\_task.

### `get\_subscriptions(agent\_id: str = '') -> list[Subscription]`

Retora las suscripciones activas.

### `get\_history(channel: str = '', limit: int = 10) -> list[Event]`

Retora el historial de eventos.

### `get\_stats() -> dict[str, Any]`

Retora estadisticas del bus.

### `clear() -> int`

Limpia todas las suscripciones y eventos.
