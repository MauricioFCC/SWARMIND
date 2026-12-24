<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.library_drift`

Library Drift — retiro por OUTCOME de skill libraries auto-evolutivas.

## `DriftPolicy`

Politica inmutable de retiro por outcome (Library Drift).

### `from\_env() -> DriftPolicy`

Construye la politica desde el entorno (defaults seguros).

## `DriftVerdict`

Veredicto inmutable de drift para una skill.

## `LibraryDriftManager`

Gestiona el retiro por outcome de la libreria de skills (Library Drift).

### `record\_outcome(skill\_name: str, \*, success: bool, used: bool = True) -> None`

Registra el outcome real de una skill en el tracker (best-effort).

### `evaluate(skill\_name: str) -> DriftVerdict`

Evalua la skill contra la politica de drift (protect/retire/keep).

### `sweep() -> list[DriftVerdict]`

Evalua todas las skills y retira las que la politica marca ``retire``.

### `report() -> dict[str, int]`

Resume el estado de la libreria segun la politica de drift.
