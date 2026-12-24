<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.provider_executors`

Provider executors - OpenAI, Anthropic, Google implementations.

### `execute\_openai\_compat(self, config: ProviderConfig, api\_key: str, model: str, prompt: str, max\_tokens: int) -> ExecutionResult`

Ejecuta contra APIs OpenAI-compatibles (OpenAI, Mistral, DeepSeek, etc.).

### `execute\_anthropic(self, config: ProviderConfig, api\_key: str, model: str, prompt: str, max\_tokens: int) -> ExecutionResult`

Ejecuta contra la API de Anthropic (Claude).
