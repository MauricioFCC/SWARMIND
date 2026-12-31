<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.llama_swap_config`

Configuracion, constantes y errores de ``llama\_swap\_manager``.

## `LlamaSwapError(RuntimeError)`

Error de comunicacion o ciclo de vida con llama-swap.

### `resolve\_config() -> BackendConfig`

Resuelve la config del backend desde el entorno (SSOT backend\_config).

**Retorna:** BackendConfig con base\_url/launcher/timeouts/retry efectivos.

**Lanza:**

- `ValueError`: Si una combinacion de entorno viola las invariantes.
