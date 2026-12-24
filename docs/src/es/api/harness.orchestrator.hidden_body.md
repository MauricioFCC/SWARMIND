<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.hidden_body`

hidden\_body.py — Puntaje por cuerpo de skill (hidden-body asymmetry).

### `tokenize(text: str) -> set[str]`

Tokeniza texto en palabras normalizadas (minusculas y sin acentos).

### `combine\_hidden\_body\_score(metadata\_score: float, body\_score: float) -> float`

Combina la similitud de metadata y el puntaje de cuerpo con pesos 0.5/0.5.

### `read\_skill\_body(path: str) -> str`

Lee el cuerpo de un skill/agente, prefiriendo la version ``.min.md``.
