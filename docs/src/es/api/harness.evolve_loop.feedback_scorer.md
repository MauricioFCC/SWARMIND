<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.feedback_scorer`

Feedback scorer — escribe efectividad de skill/agente en colecciones de valor.

### `score\_outcome(store: Any, skill\_name: str \| None, \*, success: bool, agent\_role: str \| None = None, metrics: dict[str, Any] \| None = None, state\_snapshot: dict[str, Any] \| None = None) -> bool`

Puntua un outcome en las colecciones de valor (best-effort).

### `run\_report(store: Any) -> dict[str, int]`

Cuenta filas por coleccion de valor (alimenta el health-check).
