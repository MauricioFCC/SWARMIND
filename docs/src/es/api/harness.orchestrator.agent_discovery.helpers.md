<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.agent_discovery.helpers`

Agent Discovery helpers — alias, capacidades, dominios e intents.

### `build\_alias\_map(agents: dict[str, dict[str, Any]]) -> dict[str, str]`

Construye un mapa de alias -> nombre canonico desde los agentes descubiertos.

### `resolve\_agent\_name(alias\_or\_name: str, agents: dict[str, Any] \| None = None) -> str`

Resuelve un alias o nombre a su nombre canonico de agente.

### `get\_all\_capabilities(agents: dict[str, Any] \| None = None) -> dict[str, list[str]]`

Retorna un dict con nombre de agente -> lista de capacidades.

### `get\_agent\_for\_domain(domain: str, agents: dict[str, Any] \| None = None) -> str`

Retorna el agente primario para un dominio dado.

### `list\_agents(agents: dict[str, Any] \| None = None) -> list[str]`

Retorna lista ordenada de nombres de agentes.

### `build\_intent\_map(agents: dict[str, Any] \| None = None) -> dict[str, str]`

Construye un mapa de keyword -> agente desde los triggers de cada agente.
