<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.agent_bus.async_bus`

AsyncAgentBus — version asincrona para PaCoRe (ADR-0017).

## `AsyncAgentBus`

AgentBus asincrono con asyncio.Queue para coordinacion PaCoRe.

### `post\_message(channel: str, message: Any) -> None`

Publicar mensaje en un canal (non-blocking).

### `consume(channel: str, timeout: float = 30.0) -> Any`

Consumir mensaje de un canal con timeout.

### `get\_queue\_size(channel: str) -> int`

Tamanio actual de la cola de un canal.
