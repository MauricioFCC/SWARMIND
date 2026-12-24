<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.keyword_match`

keyword\_match.py — matching de keywords por frontera de palabra (anti falsos positivos).

### `normalize(text: str) -> str`

Normaliza texto para matching: minusculas, sin acentos, guiones a espacio.

### `contains\_word(text: str, keyword: str) -> bool`

True si `keyword` aparece como palabra completa en `text` (normalizados).

### `match\_keywords(text: str, keywords: Iterable[str]) -> tuple[str, ...]`

Devuelve las keywords (originales) que matchean como palabra en `text`.

### `score\_keywords(text: str, keywords: Iterable[str]) -> int`

Cuenta cuantas keywords matchean como palabra en `text`.
