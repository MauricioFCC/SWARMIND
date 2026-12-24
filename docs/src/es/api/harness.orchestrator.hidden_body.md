<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.hidden_body`

hidden\_body.py — Puntaje por cuerpo de skill (hidden-body asymmetry).

### `tokenize(text: str) -> set[str]`

Tokeniza texto en palabras normalizadas (minusculas y sin acentos).

**Parámetros:**

- `text`: Texto de entrada (tarea o cuerpo de skill).

**Retorna:** Conjunto de tokens normalizados; ``set()`` si el texto es vacio.

### `combine\_hidden\_body\_score(metadata\_score: float, body\_score: float) -> float`

Combina la similitud de metadata y el puntaje de cuerpo con pesos 0.5/0.5.

**Parámetros:**

- `metadata\_score`: Similitud de la metadata (tipicamente 0.0-1.0).
- `body\_score`: Puntaje del cuerpo (0.0-1.0).

**Retorna:** ``METADATA\_WEIGHT \* metadata\_score + BODY\_WEIGHT \* body\_score``.

### `read\_skill\_body(path: str) -> str`

Lee el cuerpo de un skill/agente, prefiriendo la version ``.min.md``.

**Parámetros:**

- `path`: Ruta del ``.md`` del skill/agente (puede estar vacia).

**Retorna:** Contenido del ``.min.md`` si existe; si no, el del ``.md``; ``""`` si

**Retorna:** ninguno existe o la ruta es vacia. Nunca lanza (errores de I/O se

**Retorna:** capturan y degradan a ``""``).
