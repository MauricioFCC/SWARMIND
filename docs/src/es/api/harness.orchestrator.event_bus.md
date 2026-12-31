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

**Parámetros:**

- `channel`: Canal o patron (ej: task:\*, agent:online).
- `callback`: Funcion que recibe el evento.
- `agent\_id`: ID del agente suscriptor.
- `filter\_fn`: Funcion para filtrar eventos.
- `max\_events`: Maximo de eventos (-1 = ilimitado).

**Retorna:** ID de la suscripcion.

**Lanza:**

- `ValueError`: Si channel esta vacio.

### `unsubscribe(sub\_id: str) -> bool`

Cancela una suscripcion.

**Parámetros:**

- `sub\_id`: ID de la suscripcion.

**Retorna:** True si se cancelo exitosamente.

### `publish(event: Event) -> int`

Publica un evento en el bus.

**Parámetros:**

- `event`: Evento a publicar.

**Retorna:** Numero de suscriptores notificados.

### `publish\_async(event: Event) -> asyncio.Task[int]`

Publica un evento de forma asincrona usando create\_task.

**Parámetros:**

- `event`: Evento a publicar.

**Retorna:** asyncio.Task que ejecutara la publicacion.

### `get\_subscriptions(agent\_id: str = '') -> list[Subscription]`

Retora las suscripciones activas.

**Parámetros:**

- `agent\_id`: Filtrar por agente (opcional).

**Retorna:** Lista de suscripciones.

### `get\_history(channel: str = '', limit: int = 10) -> list[Event]`

Retora el historial de eventos.

**Parámetros:**

- `channel`: Filtrar por canal (opcional).
- `limit`: Maximo de eventos a retornar.

**Retorna:** Lista de eventos recientes.

### `get\_stats() -> dict[str, Any]`

Retora estadisticas del bus.

**Retorna:** Dict con metricas del bus.

### `clear() -> int`

Limpia todas las suscripciones y eventos.

**Retorna:** Numero de suscripciones eliminadas.
