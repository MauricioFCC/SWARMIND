<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.agent_capsules`

Agent Capsules - Fusion inteligente de agentes (arXiv:2605.00410).

## `FusionStrategy(str, Enum)`

Estrategias de fusion de agentes con escalera de calidad.

## `AgentCall`

Llamada a un agente individual.

## `CapsuleResult`

Resultado de la ejecucion de una capsule.

## `AgentCapsule`

Capsula de fusion de agentes con control de calidad.

### `execute(calls: list[AgentCall], strategy: FusionStrategy \| None = None) -> CapsuleResult`

Ejecutar llamadas de agentes con fusion optima.

### `clear\_cache() -> None`

Limpiar cache interna de prompts.
