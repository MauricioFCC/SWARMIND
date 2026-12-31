<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.agent_discovery.discovery`

Agent Discovery recursive — descubrimiento recursivo de agentes.

### `discover\_agents\_recursive(agents\_dir: str \| None = None) -> dict[str, dict[str, Any]]`

Descubre agentes recursivamente desde .opencode/agents/.

**Parámetros:**

- `agents\_dir`: Directorio donde buscar (default: .opencode/agents/)

**Retorna:** Dict[str, Dict] con nombre del agente -> perfil

**Retorna:** Cada perfil contiene: name, domain, triggers, capabilities, aliases, description
