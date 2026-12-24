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

### `search\_lessons(query: str, top\_k: int = 5) -> list[CognitionLesson]`

Search cognition lessons by semantic similarity.

### `get\_lesson\_by\_id(lesson\_id: str) -> CognitionLesson \| None`

Retrieve a single cognition lesson by its ID.

### `has\_lesson(lesson\_id: str) -> bool`

Indica si existe una leccion con ``lesson\_id`` (metodo aditivo).

### `get\_lessons\_by\_domain(domain: str, top\_k: int = 20) -> list[CognitionLesson]`

Retrieve all lessons belonging to a given domain.

### `get\_all\_tags() -> list[str]`

Return a flat list of all unique tags across stored lessons.

### `delete\_lesson(lesson\_id: str) -> bool`

Elimina una leccion por ID.
