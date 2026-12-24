<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.worktable.creative`

Creative Worktable — Modo divergente/convergente (ReDNA).

## `CreativeWorktable`

Worktable con capacidad creativa (divergente + convergente).

### `divergent\_phase(topic: str, agents: list[str] \| None = None) -> list[CreativeIdea]`

Fase divergente: generar N ideas libremente, sin restricciones.

### `convergent\_phase(ideas: list[CreativeIdea], constraints: list[str] \| None = None) -> list[CreativeIdea]`

Fase convergente: seleccionar ideas bajo restricciones.

### `integration\_phase(ideas: list[CreativeIdea]) -> str`

Fase de integracion: combinar ideas seleccionadas en una propuesta final.
