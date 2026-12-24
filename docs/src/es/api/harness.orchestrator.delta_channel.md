<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.delta_channel`

DeltaChannel — durable execution con checkpoints delta (ADR-0041 H3).

## `DeltaChannel`

Canal de ejecucion durable con checkpoints delta (ADR-0041 H3).

### `apply\_step(step\_id: str, delta: dict[str, Any]) -> None`

Registrar y persistir el delta incremental de un paso.

### `snapshot() -> dict[str, Any]`

Devolver el estado consolidado actual y persistirlo.

### `resume() -> dict[str, Any] \| None`

Reconstruir el estado desde el ultimo snapshot + replay de deltas.

### `reset() -> None`

Limpiar el checkpoint actual (deltas + snapshots) y el estado.

### `stats() -> dict[str, int]`

Metricas de la instancia.
