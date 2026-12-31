<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.domain.ports`

Puertos (interfaces) del dominio SWARMIND — Clean Architecture hexagonal.

## `VectorStorePort(Protocol)`

Contrato minimo de un almacen vectorial (CRUD + busqueda densa/hibrida).

### `list\_collections() -> list[str]`

_Sin docstring._

### `create\_collection(name: str, schema: Any = None) -> None`

_Sin docstring._

### `insert(collection: str, vectors: Any, metadata: list[dict[str, Any]], \*\*kwargs: Any) -> list[str]`

_Sin docstring._

### `search(collection: str, query\_vector: Any, top\_k: int = 5, \*\*kwargs: Any) -> list[dict[str, Any]]`

_Sin docstring._

### `hybrid\_search(collection: str, query\_vector: Any, query\_text: str = '', top\_k: int = 5, \*\*kwargs: Any) -> list[dict[str, Any]]`

_Sin docstring._

### `delete(collection: str, ids: list[str]) -> int`

_Sin docstring._

### `delete\_collection(name: str) -> None`

_Sin docstring._

### `clear() -> None`

_Sin docstring._

### `get\_collection\_stats(name: str) -> dict[str, Any]`

_Sin docstring._

### `close() -> None`

_Sin docstring._

## `TextSearchPort(Protocol)`

Contrato opcional de busqueda lexical (BM25/FTS) sobre el mismo store.

### `full\_text\_search(collection: str, query: str, top\_k: int = 10) -> list[dict[str, Any]]`

_Sin docstring._

## `BinarySearchPort(Protocol)`

Contrato opcional de KNN cuantizado (1 bit + rescore exacto).

### `search\_binary(collection: str, query\_vector: Any, top\_k: int = 10, oversample: int = 3, \*\*kwargs: Any) -> list[dict[str, Any]]`

_Sin docstring._

## `EmbeddingPort(Protocol)`

Contrato de un generador de embeddings.

### `embed(text: str) -> list[float]`

_Sin docstring._

### `embed\_batch(texts: list[str]) -> list[list[float]]`

_Sin docstring._

## `LLMPort(Protocol)`

Contrato de un modelo de lenguaje.

### `complete(prompt: str, \*\*kwargs: Any) -> str`

_Sin docstring._

## `MemoryPort(Protocol)`

Contrato de memoria clave-valor persistente.

### `get(key: str) -> Any`

_Sin docstring._

### `set(key: str, value: Any) -> None`

_Sin docstring._

### `delete(key: str) -> None`

_Sin docstring._

## `EventBusPort(Protocol)`

Contrato de bus de eventos pub/sub.

### `publish(topic: str, payload: Any) -> None`

_Sin docstring._

### `subscribe(topic: str, handler: Any) -> None`

_Sin docstring._
