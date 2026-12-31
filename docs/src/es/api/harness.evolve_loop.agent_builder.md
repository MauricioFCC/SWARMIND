<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.agent_builder`

Agent Builder — Construye agentes que funcionan, elimina el resto.

## `AgentBuilder(\_AgentBuilderMixin)`

Construye agentes especializados desde patrones de tareas exitosas.

## `AgentPruner(\_AgentPrunerMixin)`

Elimina agentes que no funcionan.

### `run\_agent\_evolution(dry\_run: bool = False) -> dict[str, Any]`

Ejecuta el ciclo completo de evolucion de agentes:

**Parámetros:**

- `dry\_run`: Si True, no hace cambios.

**Retorna:** Dict con estadisticas de build y prune.
