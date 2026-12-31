<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.context_compression`

context\_compression — Estrategias de compresion de ventana de contexto.

### `summarize\_conversation(self: Any, section: Any) -> bool`

Summarize conversation history to fit within budget.

**Parámetros:**

- `self`: Instancia de ContextWindowManager.
- `section`: ContextSection con el historial de conversacion.

**Retorna:** True si se comprimio algo.

### `compress\_tool\_outputs(self: Any, section: Any) -> bool`

Comprime tool outputs con Observation Masking primero, luego truncado legacy.

**Parámetros:**

- `self`: Instancia de ContextWindowManager.
- `section`: ContextSection con tool outputs.

**Retorna:** True si se comprimio algo.

### `hard\_truncate(self: Any, window: Any) -> Any`

Last resort: hard truncate at token limit.

**Parámetros:**

- `self`: Instancia de ContextWindowManager.
- `window`: ContextWindow a truncar.

**Retorna:** ContextWindow truncado.

### `aggressive\_compress(text: str) -> str`

Compress text aggressively by removing redundant whitespace/lines.

**Parámetros:**

- `text`: Texto a comprimir.

**Retorna:** Texto comprimido (max 1000 chars).

### `summarize\_messages(messages: list[dict[str, Any]]) -> str`

Summarize a list of messages.

**Parámetros:**

- `messages`: Lista de mensajes con 'role' y 'content'.

**Retorna:** Resumen textual de los mensajes.
