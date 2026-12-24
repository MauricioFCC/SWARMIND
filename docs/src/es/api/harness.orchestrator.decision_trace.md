<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.decision_trace`

Decision Trace (X-Swarmind-Decision) — ADR-0033.

## `DecisionRecord`

Registro inmutable de una decision de routing.

### `to\_dict() -> dict`

Convierte el registro a un dict JSON-serializable.

### `to\_header() -> str`

Formatea el registro como cabecera HTTP X-Swarmind-Decision.

## `DecisionTrace`

Traza thread-safe de decisiones con politica de eviction por antiguedad.

### `record(decision: DecisionRecord) -> str`

Anade un registro al trace y aplica eviction si hay exceso.

### `get\_trace(task\_id: str) -> list[dict]`

Devuelve los registros de un task en orden de insercion.

### `last\_decision() -> DecisionRecord \| None`

Devuelve el registro mas recientemente insertado.

### `to\_json() -> str`

Serializa el trace completo a JSON.

### `clear() -> None`

Vacia el trace por completo (registros y orden).

### `format\_decision\_header(record: DecisionRecord) -> str`

Alias de DecisionRecord.to\_header para uso funcional.

### `default\_trace() -> DecisionTrace`

Devuelve el trace global compartido (singleton lazy, thread-safe).

### `reset\_default\_trace() -> None`

Reinicia el trace global (solo para tests; no usar en produccion).
