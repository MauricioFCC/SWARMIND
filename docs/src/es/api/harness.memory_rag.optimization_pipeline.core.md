<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.optimization_pipeline.core`

Clase principal ``OptimizationPipeline`` para el paquete homonimo.

## `OptimizationPipeline(\_CompactionPipelineMixin, \_ContextBuilderMixin)`

Pipeline completo de optimizacion para llamadas LLM.

### `optimize(\*, agent\_id: str = 'default', session\_id: str = '', system\_parts: dict[str, str] \| None = None, user\_message: str = '', rag\_context: str = '', conversation\_history: list[dict[str, Any]] \| None = None, tool\_outputs: str = '', agent\_priority: int = PRIORITY\_NORMAL, force\_no\_cache: bool = False, \*\*kwargs) -> OptimizationResult`

Optimize a complete LLM call and return ``OptimizationResult``.

### `record\_response(agent\_id: str, prompt: str, response: str, session\_id: str = '', success: bool = True) -> None`

Record an LLM response for cache updating and budget tracking.

### `end\_session(session\_id: str) -> None`

Clean up resources for a session.

### `get\_stats() -> dict[str, Any]`

Return pipeline statistics.

### `create\_pipeline(\*\*kwargs) -> OptimizationPipeline`

Create a pre-configured optimization pipeline.
