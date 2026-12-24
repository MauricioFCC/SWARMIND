<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.observability.opentelemetry_agent`

OpenTelemetry Agent — Trazabilidad distribuida para sistemas multi-agente.

## `AgentTracer`

Tracer para sistemas multi-agente con semantic conventions.

### `start\_span(name: str, attributes: dict[str, Any] \| None = None)`

Iniciar un span.

### `start\_genai\_span(operation: str = 'invoke\_agent', model: str \| None = None, provider: str = GENAI\_PROVIDER, attributes: dict[str, Any] \| None = None)`

Iniciar un span con semantic conventions GenAI estables 2026.

### `trace\_agent(agent\_type: str, action: str = 'execute')`

Decorador para trazar automaticamente llamadas de agentes.
