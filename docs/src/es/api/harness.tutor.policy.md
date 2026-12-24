<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.tutor.policy`

Modo tutor puro: estados y transiciones (sin I/O ni LLM).

## `TutorMode(str, Enum)`

Modo de la sesión (``off`` no se persiste como sesión).

## `HintLevel(IntEnum)`

Escalera de ayuda; ``SOLUTION`` solo con confirmación explícita.

## `TutorSession`

Estado inmutable de una sesión de tutoría.

### `to\_dict() -> dict[str, object]`

Serializa la sesión a JSON.

### `from\_dict(data: dict[str, object]) -> TutorSession`

Reconstruye una sesión desde su JSON.

## `TutorPolicy`

Transiciones puras del modo tutor (sin I/O).

### `start(topic: str, mode: TutorMode \| str = TutorMode.GUIDE, \*, now: datetime \| None = None) -> TutorSession`

Crea una sesión nueva en el nivel ``QUESTION``.

### `record\_attempt(session: TutorSession, \*, correct: bool, note: str = '', now: datetime \| None = None) -> TutorSession`

Registra un intento; un acierto programa la revisión espaciada.

### `next\_hint(session: TutorSession) -> TutorSession`

Sube como máximo un nivel, con tope ``PARTIAL``.

### `reveal\_solution(session: TutorSession, \*, confirm: bool) -> TutorSession`

Revela la solución SOLO con confirmación explícita.

**Lanza:**

- `ValueError`: Si ``confirm`` es False (petición no explícita).

### `repeat(session: TutorSession) -> TutorSession`

Reinicia la escalera a ``QUESTION`` (repaso sin bajar intentos).

### `review\_schedule(session: TutorSession, \*, now: datetime \| None = None) -> tuple[str, ...]`

Fechas ISO de revisión (1/7/16/35 días) desde el último intento.

### `directive(session: TutorSession) -> str`

Bloque de prompt que impone el contrato socrático.
