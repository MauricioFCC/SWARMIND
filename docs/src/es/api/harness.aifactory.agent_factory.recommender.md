<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.aifactory.agent_factory.recommender`

Motor de recomendacion de plantillas del On-Demand Agent Factory.

## `AgentRecommender`

Motor de recomendacion de plantillas por keywords (QueryAnalysis).

### `recommend(task: str, registry: AgentTemplateRegistry) -> AgentTemplate`

Recomienda el template mas similar a la tarea.

**Parámetros:**

- `task`: Descripcion de la tarea del usuario.
- `registry`: Catalogo de plantillas a consultar.

**Retorna:** AgentTemplate recomendado (o fallback si no hay coincidencias).
