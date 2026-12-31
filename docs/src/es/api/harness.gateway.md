<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.gateway`

Message Gateway — Abstract multi-channel messaging layer.

## `Message`

A message exchanged through a gateway.

### `to\_dict() -> dict[str, str]`

To dict.

## `MessageGateway(abc.ABC)`

Abstract message gateway. Subclasses must implement send and receive.

### `send(message: Message) -> bool`

Send a message through this gateway. Returns True on success.

### `receive() -> list[Message]`

Receive pending messages from this gateway.

### `is\_active() -> bool`

Return True if this gateway is fully configured and operational.

## `CliGateway(MessageGateway)`

CLI message gateway — reads from stdin, writes to stdout.

### `send(message: Message) -> bool`

Write a message to stdout.

### `receive() -> list[Message]`

Read a single line from stdin (if available) and return as message.

### `is\_active() -> bool`

Is active.

## `SlackGateway(MessageGateway)`

Slack message gateway. Requires a Slack Bot Token.

### `send(message: Message) -> bool`

Send.

### `receive() -> list[Message]`

Receive.

### `is\_active() -> bool`

Is active.

## `TelegramGateway(MessageGateway)`

Telegram message gateway. Requires a Bot Token and Chat ID.

### `send(message: Message) -> bool`

Send.

### `receive() -> list[Message]`

Receive.

### `is\_active() -> bool`

Is active.

### `create\_gateway(gateway\_type: str, config: dict[str, Any] \| None = None) -> MessageGateway`

Factory function to create the appropriate gateway.

**Parámetros:**

- `gateway\_type`: One of "cli", "slack", "telegram".
- `config`: Optional dict with keys like ``token``, ``channel``, ``chat\_id``.

**Retorna:** A ``MessageGateway`` instance.

**Lanza:**

- `ValueError`: If the gateway type is unknown.

### `load\_gateway\_config() -> dict[str, Any]`

Load gateway configuration from gateway\_config.yaml.

## `GatewayManager`

Manages multiple gateways and provides a unified send/receive interface.

### `send\_all(message: Message) -> dict[str, bool]`

Send a message through all active gateways.

### `receive\_all() -> dict[str, list[Message]]`

Receive messages from all active gateways.

### `get\_gateway(name: str) -> MessageGateway \| None`

Get a specific gateway by name.

### `list\_active\_gateways() -> list[str]`

Return names of active gateways.

### `list\_all\_gateways() -> list[str]`

Return names of all configured gateways.
