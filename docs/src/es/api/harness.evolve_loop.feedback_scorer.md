<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.feedback_scorer`

Feedback scorer — escribe efectividad de skill/agente en colecciones de valor.

### `score\_outcome(store: Any, skill\_name: str \| None, \*, success: bool, agent\_role: str \| None = None, metrics: dict[str, Any] \| None = None, state\_snapshot: dict[str, Any] \| None = None) -> bool`

Puntua un outcome en las colecciones de valor (best-effort).

**Parámetros:**

- `store`: Vector store inyectado (``None`` => no-op).
- `skill\_name`: Nombre de la skill usada (``None`` => no escribe skill).
- `success`: True si la trayectoria fue correcta.
- `agent\_role`: Rol del agente (``None`` => no escribe performance).
- `metrics`: Metricas adicionales serializadas a JSON.
- `state\_snapshot`: Snapshot del estado restaurado para credit assignment
(frontier: arXiv:2604.09459 — restored-state comparison).

**Retorna:** True si al menos una fila se escribio.

### `run\_report(store: Any) -> dict[str, int]`

Cuenta filas por coleccion de valor (alimenta el health-check).

**Parámetros:**

- `store`: Vector store inyectado.

**Retorna:** Dict coleccion -> numero de filas (0 si no se pudo contar).
