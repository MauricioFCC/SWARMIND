<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.nudge_system`

Nudge System — Auto-persistencia de contexto (nudges periodicos).

## `AutoNudge`

Sistema de nudges automaticos para persistir contexto valioso.

### `tick(force: bool = False) -> dict[str, Any] \| None`

Evalua si es momento de generar un nudge.

**Parámetros:**

- `force`: Si True, fuerza el nudge aunque no haya pasado el intervalo.

**Retorna:** Dict con info del nudge creado, o None si no se creo nada.

### `force\_nudge() -> dict[str, Any] \| None`

Force a nudge regardless of interval.

### `get\_stats() -> dict[str, Any]`

Return nudge statistics.
