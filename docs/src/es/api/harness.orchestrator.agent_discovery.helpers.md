<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.agent_discovery.helpers`

Agent Discovery helpers — alias, capacidades, dominios e intents.

### `build\_alias\_map(agents: dict[str, dict[str, Any]]) -> dict[str, str]`

Construye un mapa de alias -> nombre canonico desde los agentes descubiertos.

**Parámetros:**

- `agents`: Dict de agentes descubiertos

**Retorna:** Dict[str, str] con alias -> nombre canonico del agente

### `resolve\_agent\_name(alias\_or\_name: str, agents: dict[str, Any] \| None = None) -> str`

Resuelve un alias o nombre a su nombre canonico de agente.

**Parámetros:**

- `alias\_or\_name`: Alias (@pm, @swe) o nombre ("project-manager")
- `agents`: Dict de agentes descubiertos (opcional, auto-descubre si es None)

**Retorna:** Nombre canonico del agente, o string vacio si no se encuentra.

### `get\_all\_capabilities(agents: dict[str, Any] \| None = None) -> dict[str, list[str]]`

Retorna un dict con nombre de agente -> lista de capacidades.

**Parámetros:**

- `agents`: Dict de agentes (auto-descubre si es None)

**Retorna:** Dict[str, List[str]] con capacidades por agente

### `get\_agent\_for\_domain(domain: str, agents: dict[str, Any] \| None = None) -> str`

Retorna el agente primario para un dominio dado.

**Parámetros:**

- `domain`: Nombre del dominio
- `agents`: Dict de agentes (auto-descubre si es None)

**Retorna:** Nombre del agente, o "project-manager" como fallback

### `list\_agents(agents: dict[str, Any] \| None = None) -> list[str]`

Retorna lista ordenada de nombres de agentes.

**Parámetros:**

- `agents`: Dict de agentes (auto-descubre si es None)

**Retorna:** Lista ordenada de nombres

### `build\_intent\_map(agents: dict[str, Any] \| None = None) -> dict[str, str]`

Construye un mapa de keyword -> agente desde los triggers de cada agente.

**Parámetros:**

- `agents`: Dict de agentes (auto-descubre si es None)

**Retorna:** Dict[str, str] con keyword -> nombre de agente
