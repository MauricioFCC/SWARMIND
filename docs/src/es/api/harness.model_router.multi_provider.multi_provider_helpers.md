<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.multi_provider.multi_provider_helpers`

Helpers privados de ejecucion multi-proveedor (sin estado).

### `resolve\_max\_tokens(agent\_role: str, max\_tokens: int \| None) -> int`

Resuelve el límite de tokens: override explícito o tabla por rol.

**Parámetros:**

- `agent\_role`: Rol del agente solicitante.
- `max\_tokens`: Override explícito o None.

**Retorna:** Límite de tokens de salida a usar.

### `missing\_api\_key\_result(config: ProviderConfig, provider\_name: str, model: str) -> ExecutionResult`

Construye el error de API key ausente para un proveedor.

**Parámetros:**

- `config`: Configuración del proveedor.
- `provider\_name`: Nombre del proveedor.
- `model`: Modelo solicitado.

**Retorna:** ExecutionResult fallido con reason WHAT/WHY/WHERE.

### `unhandled\_error\_result(provider\_name: str, model: str, exc: Exception) -> ExecutionResult`

Construye el error de excepción no manejada en el handler.

**Parámetros:**

- `provider\_name`: Nombre del proveedor.
- `model`: Modelo solicitado.
- `exc`: Excepción capturada.

**Retorna:** ExecutionResult fallido con el detalle de la excepción.
