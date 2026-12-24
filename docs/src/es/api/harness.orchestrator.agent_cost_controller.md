<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.agent_cost_controller`

Agent Cost Controller — Monitoreo y control de costos de agentes.

## `AgentCostRecord`

Registro de costos de un agente individual.

## `AgentCostController`

Controlador de costos de agentes.

### `register\_call(agent: str, prompt: str, tokens: int, session\_id: str = 'default') -> bool`

Registra una llamada de agente y verifica limites de costo.

**Parámetros:**

- `agent`: Nombre del agente que realiza la llamada.
- `prompt`: Texto del prompt enviado al agente.
- `tokens`: Cantidad de tokens consumidos en la llamada.
- `session\_id`: Identificador de sesion. Por defecto 'default'.

**Retorna:** True si la llamada esta dentro de los limites,

**Retorna:** False si debe detenerse por costo excesivo o loop detectado.

### `get\_stats() -> dict[str, Any]`

Retorna estadisticas de uso de todos los agentes registrados.

**Retorna:** Diccionario con agente como clave y dict con 'tokens',

**Retorna:** 'calls' y 'loops' como valores.

### `reset(agent: str \| None = None) -> None`

Reinicia los registros de costo.

**Parámetros:**

- `agent`: Si se especifica, reinicia solo ese agente.
Si es None, reinicia todos los registros.
