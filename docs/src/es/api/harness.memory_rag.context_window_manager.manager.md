<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.context_window_manager.manager`

Gestor de ventana de contexto para el paquete ``context\_window\_manager``.

### `observation\_masking\_default() -> bool`

Resuelve si Observation Masking debe estar activo por defecto (FR-A3).

## `ContextWindowManager(StatsMixin)`

Gestiona la ventana de contexto para llamadas LLM.

### `create\_window() -> ContextWindow`

Create a new context window with the global budget.

### `optimize(window: ContextWindow) -> ContextWindow`

Optimize a context window to fit within budget.

### `compact\_history(history: list[dict[str, Any]], max\_messages: int = 8) -> list[dict[str, Any]]`

Compacta historial de conversacion usando sliding window + summary.
