<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.failure_distiller`

Failure distillation — fallos resueltos → skills reutilizables de avoidance.

## `FailureDistiller`

Destila fallos resueltos del registry en skills reutilizables.

### `distill(\*, max\_skills: int = 10) -> list[ProceduralSkill]`

Genera skills de avoidance a partir de fallos resueltos.

### `preview(\*, max\_skills: int = 10) -> list[FailureRecord]`

Proyecta que fallos se destilarian SIN persistir nada en memoria.
