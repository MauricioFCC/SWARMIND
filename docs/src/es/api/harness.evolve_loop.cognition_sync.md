<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.cognition_sync`

Cognition store synchronisation.

## `CognitionLesson`

A single cognition artefact / lesson stored in the collection.

### `to\_dict() -> dict[str, Any]`

To dict.

### `from\_dict(data: dict[str, Any]) -> CognitionLesson`

From dict.

## `CognitionSync`

Synchronises cognition artefacts with the vector store.

### `add\_lesson(title: str, content: str, domain: str, tags: list[str] \| None = None, metrics: dict[str, Any] \| None = None, \*, lesson\_id: str \| None = None) -> CognitionLesson`

Create a new cognition lesson and persist it to the store.

**Parámetros:**

- `title`: Short title for the lesson.
- `content`: Full lesson text / insight.
- `domain`: Knowledge domain (e.g. ``"trading"``, ``"ml"``, ``"infra"``).
- `tags`: Optional list of tags for filtering.
- `metrics`: Optional dict of numeric or categorical metrics.
- `lesson\_id`: Id deterministico opcional (KW-only). Si es ``None`` se
genera un UUID. Se usa para siembras idempotentes (p. ej.
``CognitionSeeder``), donde el mismo origen debe producir el
mismo id para deduplicar.

**Retorna:** The newly created ``CognitionLesson``.

### `search\_lessons(query: str, top\_k: int = 5) -> list[CognitionLesson]`

Search cognition lessons by semantic similarity.

**Parámetros:**

- `query`: Natural language query string.
- `top\_k`: Maximum number of results to return.

**Retorna:** List of ``CognitionLesson`` instances ordered by relevance.

### `get\_lesson\_by\_id(lesson\_id: str) -> CognitionLesson \| None`

Retrieve a single cognition lesson by its ID.

**Parámetros:**

- `lesson\_id`: The UUID of the lesson.

**Retorna:** The ``CognitionLesson`` or ``None`` if not found.

### `has\_lesson(lesson\_id: str) -> bool`

Indica si existe una leccion con ``lesson\_id`` (metodo aditivo).

**Parámetros:**

- `lesson\_id`: Identificador de la leccion (p. ej. ``"adr-0092"``).

**Retorna:** ``True`` si existe; ``False`` si no existe, si el id es vacio, o si

**Retorna:** el store falla (best-effort, logueado).

### `get\_lessons\_by\_domain(domain: str, top\_k: int = 20) -> list[CognitionLesson]`

Retrieve all lessons belonging to a given domain.

**Parámetros:**

- `domain`: Domain string to filter by.
- `top\_k`: Maximum results.

**Retorna:** List of ``CognitionLesson`` instances.

### `get\_all\_tags() -> list[str]`

Return a flat list of all unique tags across stored lessons.

### `delete\_lesson(lesson\_id: str) -> bool`

Elimina una leccion por ID.

**Parámetros:**

- `lesson\_id`: Id de la leccion a eliminar.

**Retorna:** ``True`` si existia y se elimino; ``False`` si no existia o fallo.
