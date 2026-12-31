<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.backend_config`

backend\_config.py — SSOT de configuracion del backend local y presupuesto GPU.

### `discover\_executable() -> Path \| None`

Descubre el binario de llama-swap (env -> which -> candidatos del SO).

**Retorna:** Ruta al ejecutable o ``None`` si no se encontro en ningun lugar.

### `discover\_config\_file() -> Path \| None`

Descubre el YAML de modelos (env -> rutas tipicas multiplataforma).

**Retorna:** Ruta al config o ``None`` si no se encontro.

## `GpuBudget`

Presupuesto GPU y techo de contexto anti-TDR (configurable por entorno).

### `from\_env() -> GpuBudget`

Construye el presupuesto desde el entorno (defaults de 8GB).

**Retorna:** GpuBudget con los overrides presentes.

**Lanza:**

- `ValueError`: Si una combinacion de env viola las invariantes.

## `RamBudget`

Presupuesto RAM anti-volcado/OOM (configurable por entorno).

### `from\_env() -> RamBudget`

Construye el presupuesto RAM desde el entorno (defaults 16GB).

**Retorna:** RamBudget con los overrides presentes.

**Lanza:**

- `ValueError`: Si una combinacion de env viola las invariantes.

## `BackendConfig`

Configuracion del backend local OpenAI-compatible (override por entorno).

### `from\_env() -> BackendConfig`

Construye la config desde el entorno (alias legacy soportado).

**Retorna:** BackendConfig con los overrides presentes.

**Lanza:**

- `ValueError`: Si una combinacion de env viola las invariantes.
