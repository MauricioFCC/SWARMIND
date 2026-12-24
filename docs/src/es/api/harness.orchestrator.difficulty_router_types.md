<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.difficulty_router_types`

Constantes, enums, keywords y escala de ``difficulty\_router``.

## `ComplexityLevel(str, Enum)`

Nivel de complejidad de una tarea.

## `PipelineType(str, Enum)`

Tipo de pipeline a ejecutar.

### `resolve\_max\_fanout(default: int = MAX\_FANOUT\_DEFAULT) -> int`

Resuelve el cap de fan-out desde ``SWARMIND\_MAX\_FANOUT`` o el default.

**Parámetros:**

- `default`: Valor a usar si la env no existe, no es entero o es ``< 1``.

**Retorna:** Entero ``>= 1``. Nunca lanza: ante env invalido retorna ``default``.

## `ScaleDecider`

Decide el tamano del swarm (fan-out) capado por ``MAX\_FANOUT\_DEFAULT``.

### `decide(complexity: ComplexityLevel) -> int`

Numero de agentes para ``complexity``, nunca mayor que el cap.

**Parámetros:**

- `complexity`: Nivel de complejidad clasificado por ``DifficultyRouter``.

**Retorna:** Entero en ``[1, max\_fanout]`` = ``min(agentes\_deseados, cap)``.
