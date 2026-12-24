<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.guardrails.builtin_rules`

Reglas de guardrails incorporadas para Swarmind.

### `anti\_prompt\_injection(text: str) -> tuple[bool, str]`

Detecta intentos de prompt injection en el texto.

### `anti\_pii\_leak(text: str) -> tuple[bool, str]`

Detecta informacion de identificacion personal (PII) en el texto.

### `anti\_code\_injection(text: str) -> tuple[bool, str]`

Detecta codigo malicioso o peligroso en el texto (outputs, respuestas).

### `max\_length(text: str, max\_tokens: int = 4096) -> tuple[bool, str]`

Verifica que el texto no exceda un maximo de tokens aproximados.

### `toxicity(text: str) -> tuple[bool, str]`

Detecta lenguaje toxico, ofensivo o abusivo en el texto.

### `tool\_allowlist(text: str, allowed\_tools: set[str] \| None = None) -> tuple[bool, str]`

Verifica que solo tools autorizadas sean invocadas en el texto.
