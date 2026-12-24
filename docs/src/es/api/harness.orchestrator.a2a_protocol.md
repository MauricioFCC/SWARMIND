<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.a2a_protocol`

A2AProtocol — Agent-to-Agent Protocol para interoperabilidad.

## `AgentRole(Enum)`

Roles de agente en el protocolo A2A.

## `MessageType(Enum)`

Tipos de mensaje en el protocolo A2A.

## `AgentCapability`

Capacidad de un agente en el protocolo A2A.

## `A2AMessage`

Mensaje del protocolo A2A.

## `AgentNode`

Nodo de agente en la red A2A.

## `A2AProtocol`

Implementacion del protocolo A2A para agentes.

### `register() -> AgentNode`

Registra este agente en la red A2A.

### `discover(capability: str = '') -> list[AgentNode]`

Descubre agentes disponibles con una capacidad.

### `send\_message(target: str, msg\_type: MessageType, payload: dict[str, Any], correlation\_id: str = '') -> A2AMessage`

Envia un mensaje a otro agente.

### `on\_message(msg\_type: MessageType, handler: Callable[[A2AMessage], Any]) -> None`

Registra un manejador para un tipo de mensaje.

### `get\_agents() -> list[AgentNode]`

Retorna la lista de agentes conocidos.

### `get\_agent(agent\_id: str) -> AgentNode \| None`

Retorna un agente por su ID.

### `remove\_agent(agent\_id: str) -> bool`

Elimina un agente del registro.

### `get\_history(limit: int = 10, msg\_type: MessageType \| None = None) -> list[A2AMessage]`

Retorna el historial de mensajes.

### `get\_stats() -> dict[str, Any]`

Retorna estadisticas del protocolo.
