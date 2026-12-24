<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.common`

Common — Shared utilities for the entire harness.

### `fallback\_embedding(text: str, dim: int = EMBEDDING\_DIM) -> np.ndarray`

Deterministic character-frequency embedding vector (vectorizado).

### `estimate\_tokens(text: str, minimum: int = 1) -> int`

Token estimation: usa tiktoken si disponible, fallback a chars/4.

**Parámetros:**

- `text`: Texto a estimar.
- `minimum`: Cota inferior del resultado (default: 1). Los modulos
que auditan frontmatter vacio pasan ``minimum=0`` para que
el texto vacio cueste 0 tokens.

**Retorna:** Numero estimado de tokens (>= ``minimum``).

### `compression\_pct(before: int, after: int) -> float`

Calcula el porcentaje de compresion.

**Parámetros:**

- `before`: Tamano original.
- `after`: Tamano comprimido.

**Retorna:** Porcentaje de compresion (0-100), redondeado a 1 decimal.

### `avg\_compression\_pct(total\_before: int, total\_saved: int) -> float`

Calcula el porcentaje de compresion promedio.

**Parámetros:**

- `total\_before`: Suma de tamanos originales.
- `total\_saved`: Suma de caracteres/tokens ahorrados.

**Retorna:** Porcentaje promedio de compresion.

### `keyword\_match\_score(text: str, keyword\_map: dict[str, Any], default: Any = None, score\_key: str = 'score') -> tuple[Any, int]`

Matches text against a keyword map returning best match + score.

**Parámetros:**

- `text`: Text to match against.
- `keyword\_map`: Mapping of keyword -> result or keyword -> {score: int, ...}.
- `default`: Default result if no match found.
- `score\_key`: Key to extract score from value dict (default: 'score').

**Retorna:** Tuple of (best\_result, best\_score).

## `StatsMixin`

Mixin that adds get\_stats() with avg\_compression\_pct to any class

### `get\_stats() -> dict[str, Any]`

Return stats with avg\_compression\_pct computed.

### `truncate\_by\_budget(items: list[Any], get\_tokens: callable, budget: int, safety\_margin: float = 0.9, sort\_key: callable \| None = None, reverse: bool = True) -> list[Any]`

Truncate a list of items to fit within a token budget.

**Parámetros:**

- `items`: List of items to truncate.
- `get\_tokens`: Callable(item) -> int (token count for item).
- `budget`: Maximum total tokens.
- `safety\_margin`: Fraction of budget to use (default 0.9 = 90%).
- `sort\_key`: Optional key function for sorting.
- `reverse`: Sort in reverse order (default True = highest first).

**Retorna:** Truncated list of items that fit within budget.

### `short\_hash(content: str, length: int = 12) -> str`

Hash corto determinista (handles de artifacts/snapshots/traces).

**Parámetros:**

- `content`: Texto a hashear.
- `length`: Longitud del hex (>= 1).

**Retorna:** Prefijo hexadecimal (determinista por contenido).

**Lanza:**

- `ValueError`: Si length < 1 (WHAT+WHY+WHERE).

### `utc\_now\_iso() -> str`

Timestamp UTC ISO-8601 actual (unifica 99 sitios).

**Retorna:** `datetime.now(UTC).isoformat()`.

### `safe\_json\_loads(text: object, default: Any = None) -> Any`

JSON parse defensivo (unifica 15 try/except repetidos).

**Parámetros:**

- `text`: Texto JSON o valor ya parseado (se retorna tal cual si no
es str).
- `default`: Valor si falla el parse (None por defecto).

**Retorna:** Objeto parseado, el valor original si no es str, o default.

### `env\_int(name: str, default: int, \*, source: str = 'env', log: logging.Logger \| None = None) -> int`

Lee un entero de entorno (default si ausente, vacío o inválido).

**Parámetros:**

- `name`: Nombre de la variable de entorno.
- `default`: Valor si falta o no parsea.
- `source`: Etiqueta del llamador para el warning.
- `log`: Logger a usar; ``None`` usa el del módulo.

**Retorna:** Entero parseado o ``default``; nunca lanza por valor inválido.

### `env\_float(name: str, default: float, \*, source: str = 'env', log: logging.Logger \| None = None) -> float`

Lee un flotante de entorno (default si ausente, vacío o inválido).

**Parámetros:**

- `name`: Nombre de la variable de entorno.
- `default`: Valor si falta o no parsea.
- `source`: Etiqueta del llamador para el warning.
- `log`: Logger a usar; ``None`` usa el del módulo.

**Retorna:** Flotante parseado o ``default``; nunca lanza por valor inválido.
