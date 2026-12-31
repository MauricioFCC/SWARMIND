<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.delta_channel`

DeltaChannel — durable execution con checkpoints delta (ADR-0041 H3).

## `DeltaChannel`

Canal de ejecucion durable con checkpoints delta (ADR-0041 H3).

### `apply\_step(step\_id: str, delta: dict[str, Any]) -> None`

Registrar y persistir el delta incremental de un paso.

**Parámetros:**

- `step\_id`: Identificador unico del paso (non-empty, chars seguros).
- `delta`: Cambio incremental JSON-serializable (dict).

**Lanza:**

- `ValueError`: Si step\_id es vacio, solo espacios o con caracteres
inseguros para nombre de archivo.
- `TypeError`: Si delta no es un dict.
- `OSError`: Si la persistencia del delta falla.

### `snapshot() -> dict[str, Any]`

Devolver el estado consolidado actual y persistirlo.

**Retorna:** Copia del estado consolidado (snapshot base + deltas aplicados).

### `resume() -> dict[str, Any] \| None`

Reconstruir el estado desde el ultimo snapshot + replay de deltas.

**Retorna:** Estado consolidado reconstruido, o None si no hay estado.

**Lanza:**

- `OSError`: Si la lectura de archivos falla.

### `reset() -> None`

Limpiar el checkpoint actual (deltas + snapshots) y el estado.

### `stats() -> dict[str, int]`

Metricas de la instancia.

**Retorna:** Dict con: steps\_applied (pasos aplicados), pending\_deltas (deltas

**Retorna:** posteriores al ultimo snapshot), total\_snapshots (snapshots en

**Retorna:** disco) y storage\_bytes (tamano aproximado en disco).
