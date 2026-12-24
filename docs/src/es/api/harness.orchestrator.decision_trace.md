<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.decision_trace`

Decision Trace (X-Swarmind-Decision) — ADR-0033.

## `DecisionRecord`

Registro inmutable de una decision de routing.

### `to\_dict() -> dict`

Convierte el registro a un dict JSON-serializable.

**Retorna:** dict con las claves strategy, agent, provider, latency\_ms,

**Retorna:** score, timestamp y task\_id.

### `to\_header() -> str`

Formatea el registro como cabecera HTTP X-Swarmind-Decision.

**Retorna:** String con el formato exacto:

**Retorna:** "X-Swarmind-Decision: strategy=<s>; agent=<a>; provider=<p>;

**Retorna:** latency\_ms=<l>; score=<sc>"

## `DecisionTrace`

Traza thread-safe de decisiones con politica de eviction por antiguedad.

### `record(decision: DecisionRecord) -> str`

Anade un registro al trace y aplica eviction si hay exceso.

**Parámetros:**

- `decision`: DecisionRecord a almacenar.

**Retorna:** id unico (str) asignado al registro almacenado.

### `get\_trace(task\_id: str) -> list[dict]`

Devuelve los registros de un task en orden de insercion.

**Parámetros:**

- `task\_id`: identificador del task a filtrar.

**Retorna:** lista de dicts (to\_dict) de los registros con ese task\_id.

### `last\_decision() -> DecisionRecord \| None`

Devuelve el registro mas recientemente insertado.

**Retorna:** DecisionRecord del ultimo registro, o None si el trace esta vacio.

### `to\_json() -> str`

Serializa el trace completo a JSON.

**Retorna:** String JSON con la lista de registros en orden de insercion.

### `clear() -> None`

Vacia el trace por completo (registros y orden).

### `format\_decision\_header(record: DecisionRecord) -> str`

Alias de DecisionRecord.to\_header para uso funcional.

**Parámetros:**

- `record`: DecisionRecord a formatear.

**Retorna:** String con el header X-Swarmind-Decision del registro.

### `default\_trace() -> DecisionTrace`

Devuelve el trace global compartido (singleton lazy, thread-safe).

**Retorna:** DecisionTrace compartido del proceso.

### `reset\_default\_trace() -> None`

Reinicia el trace global (solo para tests; no usar en produccion).

**Retorna:** None.
