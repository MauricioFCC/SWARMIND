<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.observability.opentelemetry_agent`

OpenTelemetry Agent — Trazabilidad distribuida para sistemas multi-agente.

## `AgentTracer`

Tracer para sistemas multi-agente con semantic conventions.

### `start\_span(name: str, attributes: dict[str, Any] \| None = None)`

Iniciar un span.

**Parámetros:**

- `name`: Nombre del span.
- `attributes`: Atributos opcionales para el span.

**Retorna:** Context manager del span si OTel habilitado, None en caso contrario.

### `start\_genai\_span(operation: str = 'invoke\_agent', model: str \| None = None, provider: str = GENAI\_PROVIDER, attributes: dict[str, Any] \| None = None)`

Iniciar un span con semantic conventions GenAI estables 2026.

**Parámetros:**

- `operation`: Nombre de operacion estandar (invoke\_agent, chat, execute\_tool).
- `model`: Modelo LLM usado; se emite "unknown" si es None.
- `provider`: Proveedor, usado en gen\_ai.provider.name y gen\_ai.system.
- `attributes`: Atributos adicionales del span (ej. agent.\*, negocio).

**Retorna:** Context manager del span si OTel habilitado, None en caso contrario.

### `trace\_agent(agent\_type: str, action: str = 'execute')`

Decorador para trazar automaticamente llamadas de agentes.

**Parámetros:**

- `agent\_type`: Tipo de agente (builder, scientist, etc.).
- `action`: Accion (implement, research, audit, etc.).

**Retorna:** Decorador que envuelve la funcion con tracing OpenTelemetry.
