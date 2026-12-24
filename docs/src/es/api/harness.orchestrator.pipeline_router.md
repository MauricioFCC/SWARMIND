<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.pipeline_router`

pipeline\_router.py — cascada de frontera: triage barato -> frontier (FR-1).

## `RoutingDecision`

Decision inmutable de ruteo del pipeline (IMM: frozen dataclass).

## `PipelineRouter`

Cascada de frontera que integra triage SLM + heuristica + telemetria.

### `route(text: str) -> RoutingDecision`

Clasifica ``text`` y devuelve la decision de ruteo (nunca lanza).
