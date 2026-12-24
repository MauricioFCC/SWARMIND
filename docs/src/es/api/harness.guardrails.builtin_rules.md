<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.guardrails.builtin_rules`

Reglas de guardrails incorporadas para Swarmind.

### `anti\_prompt\_injection(text: str) -> tuple[bool, str]`

Detecta intentos de prompt injection en el texto.

**Parámetros:**

- `text`: Texto a inspeccionar (prompt de entrada).

**Retorna:** tuple[bool, str]: (True si hay injection, razon de la deteccion).

### `anti\_pii\_leak(text: str) -> tuple[bool, str]`

Detecta informacion de identificacion personal (PII) en el texto.

**Parámetros:**

- `text`: Texto a inspeccionar.

**Retorna:** tuple[bool, str]: (True si hay PII, descripcion de lo encontrado).

### `anti\_code\_injection(text: str) -> tuple[bool, str]`

Detecta codigo malicioso o peligroso en el texto (outputs, respuestas).

**Parámetros:**

- `text`: Texto a inspeccionar.

**Retorna:** tuple[bool, str]: (True si hay code injection, patron encontrado).

### `max\_length(text: str, max\_tokens: int = 4096) -> tuple[bool, str]`

Verifica que el texto no exceda un maximo de tokens aproximados.

**Parámetros:**

- `text`: Texto a medir.
- `max\_tokens`: Maximo de tokens permitidos (default: 4096).

**Retorna:** tuple[bool, str]: (True si excede el limite, detalle del exceso).

### `toxicity(text: str) -> tuple[bool, str]`

Detecta lenguaje toxico, ofensivo o abusivo en el texto.

**Parámetros:**

- `text`: Texto a inspeccionar.

**Retorna:** tuple[bool, str]: (True si hay toxicidad, keyword encontrada).

### `tool\_allowlist(text: str, allowed\_tools: set[str] \| None = None) -> tuple[bool, str]`

Verifica que solo tools autorizadas sean invocadas en el texto.

**Parámetros:**

- `text`: Texto a inspeccionar (debe contener nombres de tools).
- `allowed\_tools`: Conjunto de nombres de tools permitidas. Si es None,
se usa un set vacio (todo se considera no permitido).

**Retorna:** tuple[bool, str]: (True si hay tools no autorizadas, detalle).
