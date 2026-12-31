<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.longrun_handoff`

longrun\_handoff.py — estado de handoff para runs largos (SP-06).

## `HandoffItem`

Ítem del plan con su evidencia.

## `HandoffState`

Estado serializable para retomar un run largo.

### `build\_handoff(run\_id: str, objective: str, items: Sequence[HandoffItem], next\_action: str, \*, iteration: int = 0, notes: str = '') -> HandoffState`

Construye un estado de handoff con digest calculado.

**Parámetros:**

- `run\_id`: Identificador del run (no vacío).
- `objective`: Objetivo (no vacío).
- `items`: Lista de ítems.
- `next\_action`: Siguiente acción (no vacío).
- `iteration`: Iteración inicial (>=0).
- `notes`: Notas opcionales.

**Retorna:** ``HandoffState`` con ``context\_digest``.

**Lanza:**

- `ValueError`: Si el estado resultante no valida.

### `validate\_handoff(state: HandoffState) -> list[str]`

Valida schema, identidad, ítems y digest.

**Parámetros:**

- `state`: Estado a validar.

**Retorna:** Lista de incidencias (vacía si es válido).

### `advance\_handoff(state: HandoffState, item\_id: str, status: ItemStatus, \*, evidence: str = '', next\_action: str \| None = None) -> HandoffState`

Actualiza un ítem e incrementa la iteración con nuevo digest.

**Parámetros:**

- `state`: Estado actual.
- `item\_id`: Ítem a actualizar.
- `status`: Nuevo estado.
- `evidence`: Evidencia (se conserva la previa si se omite).
- `next\_action`: Siguiente acción (se conserva si None).

### `handoff\_to\_dict(state: HandoffState) -> dict[str, object]`

Serializa el handoff a dict JSON-ready.

**Parámetros:**

- `state`: Estado.

**Retorna:** Dict con ítems como lista.

### `write\_handoff(state: HandoffState, path: Path) -> Path`

Escribe el handoff como JSON validado.

**Parámetros:**

- `state`: Estado a escribir.
- `path`: Destino.

**Retorna:** Ruta escrita.

**Lanza:**

- `ValueError`: Si el estado no valida.

### `load\_handoff(path: Path) -> HandoffState`

Carga y valida un handoff JSON.

**Parámetros:**

- `path`: Archivo JSON.

**Retorna:** ``HandoffState`` reconstruido.

**Lanza:**

- `ValueError`: Si el JSON o el schema son inválidos.

### `compact\_handoff(state: HandoffState, \*, max\_chars: int = 4000) -> str`

Resumen acotado para reinyectar en un contexto nuevo.

**Parámetros:**

- `state`: Estado.
- `max\_chars`: Límite duro de caracteres (>=80).

**Retorna:** Texto de longitud ``<= max\_chars``.

**Lanza:**

- `ValueError`: Si ``max\_chars < 80``.
