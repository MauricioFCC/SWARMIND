<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.longrun_handoff`

longrun\_handoff.py — estado de handoff para runs largos (SP-06).

## `HandoffItem`

Ítem del plan con su evidencia.

## `HandoffState`

Estado serializable para retomar un run largo.

### `build\_handoff(run\_id: str, objective: str, items: Sequence[HandoffItem], next\_action: str, \*, iteration: int = 0, notes: str = '') -> HandoffState`

Construye un estado de handoff con digest calculado.

### `validate\_handoff(state: HandoffState) -> list[str]`

Valida schema, identidad, ítems y digest.

### `advance\_handoff(state: HandoffState, item\_id: str, status: ItemStatus, \*, evidence: str = '', next\_action: str \| None = None) -> HandoffState`

Actualiza un ítem e incrementa la iteración con nuevo digest.

### `handoff\_to\_dict(state: HandoffState) -> dict[str, object]`

Serializa el handoff a dict JSON-ready.

### `write\_handoff(state: HandoffState, path: Path) -> Path`

Escribe el handoff como JSON validado.

### `load\_handoff(path: Path) -> HandoffState`

Carga y valida un handoff JSON.

### `compact\_handoff(state: HandoffState, \*, max\_chars: int = 4000) -> str`

Resumen acotado para reinyectar en un contexto nuevo.
