<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.prompt_cache_builder`

Prompt Cache Builder — Construye prompts optimizados para cache de proveedores LLM.

## `CacheSection`

A section of the prompt with cache awareness.

## `PromptCacheBuilder`

Construye prompts optimizados para cache de LLM providers.

### `build(\*, system\_identity: str = '', system\_rules: str = '', system\_guardrails: str = '', tool\_definitions: str = '', output\_schema: str = '', skill\_catalog: str = '', user\_message: str = '', rag\_context: str = '', conversation\_history: str = '', loaded\_skills: str = '', session\_context: str = '', tool\_outputs: str = '', \*\*extra\_sections: str) -> str`

Construye un prompt optimizado para cache de proveedores LLM.

### `build\_chat\_messages(system\_content: str, messages: list[dict[str, str]], cache\_system: bool = True) -> list[dict[str, Any]]`

Build cache-optimized chat messages for chat-style APIs.

**Parámetros:**

- `system\_content`: System prompt content.
- `messages`: List of {"role": ..., "content": ...} messages.
- `cache\_system`: Whether to mark system message as cacheable.

**Retorna:** Messages list with cache markers.

### `estimate\_cache\_savings(prompt: str, num\_calls: int = 100) -> dict[str, Any]`

Estima el ahorro de tokens al usar prompt caching.

**Parámetros:**

- `prompt`: Prompt completo a analizar.
- `num\_calls`: Numero de llamadas a simular.

**Retorna:** Diccionario con las estimaciones de ahorro.

### `optimize\_for\_caching(prompt: str) -> str`

Reorganize an existing prompt for better cache performance.

### `get\_stats() -> dict[str, Any]`

Return builder statistics.
