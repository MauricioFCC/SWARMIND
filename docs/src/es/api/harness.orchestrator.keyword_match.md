<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.keyword_match`

keyword\_match.py — matching de keywords por frontera de palabra (anti falsos positivos).

### `normalize(text: str) -> str`

Normaliza texto para matching: minusculas, sin acentos, guiones a espacio.

**Parámetros:**

- `text`: Texto de entrada (tarea, keyword, etc.).

**Retorna:** Texto normalizado (str; "" si la entrada es vacia).

### `contains\_word(text: str, keyword: str) -> bool`

True si `keyword` aparece como palabra completa en `text` (normalizados).

**Parámetros:**

- `text`: Texto donde buscar.
- `keyword`: Keyword (simple o multi-palabra) a matchear.

**Retorna:** True si hay match por palabra; False si `keyword` es vacio.

### `match\_keywords(text: str, keywords: Iterable[str]) -> tuple[str, ...]`

Devuelve las keywords (originales) que matchean como palabra en `text`.

**Parámetros:**

- `text`: Texto donde buscar.
- `keywords`: Iterable de keywords.

**Retorna:** Tupla de keywords que matchean, en el orden de `keywords`.

### `score\_keywords(text: str, keywords: Iterable[str]) -> int`

Cuenta cuantas keywords matchean como palabra en `text`.

**Parámetros:**

- `text`: Texto donde buscar.
- `keywords`: Iterable de keywords.

**Retorna:** Numero de keywords que matchean (>= 0).
