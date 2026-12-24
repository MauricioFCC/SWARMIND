<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.session_snapshot`

session\_snapshot.py — Snapshot de sesion: estado completo a disco, vista 5KB (ADR-0082).

## `SnapshotOutput`

Resultado de guardar un snapshot.

## `SessionSnapshotter`

Snapshots de sesion con vista esencial acotada.

### `save(state: dict[str, Any]) -> SnapshotOutput`

Persiste el estado y retorna la vista esencial.

**Parámetros:**

- `state`: Estado de la sesion (JSON-serializable; claves
sugeridas: task, turns[{summary,...}], facts[...]).

**Retorna:** SnapshotOutput con handle y vista <= ESSENTIAL\_MAX\_CHARS.

### `restore(handle: str) -> dict[str, Any]`

Restaura el estado completo por handle (byte-exacto).

**Parámetros:**

- `handle`: Identificador del snapshot.

**Retorna:** Dict del estado guardado.

**Lanza:**

- `FileNotFoundError`: Si el handle no existe (WHAT+WHY+WHERE).

### `save\_snapshot(state: dict[str, Any]) -> SnapshotOutput`

Atajo: guarda con directorio default.

**Parámetros:**

- `state`: Estado de la sesion.

**Retorna:** SnapshotOutput con handle y vista.
