<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.context_window_manager.window`

Ventana de contexto para el paquete ``context\_window\_manager``.

## `ContextWindow`

The full context window for a single LLM call.

### `add\_section(name: str, content: str, priority: int \| None = None, max\_tokens: int \| None = None, frozen: bool = False) -> ContextSection`

Add or update a section.

### `get\_section(name: str) -> ContextSection \| None`

Obtiene una seccion por nombre.

### `remove\_section(name: str) -> bool`

Elimina una seccion por nombre.

### `to\_prompt(format: str = 'compact') -> str`

Render sections as a formatted prompt string.

**Parámetros:**

- `format`: 'compact' = single block, 'labeled' = with headers.

**Retorna:** Formatted prompt string.

### `to\_dict() -> dict[str, Any]`

Serializa la ventana a diccionario (sin contenido completo).
