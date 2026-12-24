<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.provider_google`

Executor de Google Gemini y sus helpers de respuesta/error.

### `execute\_google(self: Any, config: ProviderConfig, api\_key: str, model: str, prompt: str, max\_tokens: int) -> ExecutionResult`

Ejecuta contra la API de Google Gemini.

**Parámetros:**

- `config`: Configuracion del proveedor.
- `api\_key`: API key de Google.
- `model`: Modelo (ej: "gemini-1.5-pro").
- `prompt`: Prompt de entrada.
- `max\_tokens`: Maximo de tokens de salida.

**Retorna:** ExecutionResult con la respuesta.
