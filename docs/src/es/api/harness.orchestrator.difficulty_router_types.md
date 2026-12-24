<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.difficulty_router_types`

Constantes, enums, keywords y escala de ``difficulty\_router``.

## `ComplexityLevel(str, Enum)`

Nivel de complejidad de una tarea.

## `PipelineType(str, Enum)`

Tipo de pipeline a ejecutar.

### `resolve\_max\_fanout(default: int = MAX\_FANOUT\_DEFAULT) -> int`

Resuelve el cap de fan-out desde ``SWARMIND\_MAX\_FANOUT`` o el default.

## `ScaleDecider`

Decide el tamano del swarm (fan-out) capado por ``MAX\_FANOUT\_DEFAULT``.

### `decide(complexity: ComplexityLevel) -> int`

Numero de agentes para ``complexity``, nunca mayor que el cap.
