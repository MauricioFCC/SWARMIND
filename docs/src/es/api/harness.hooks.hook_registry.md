<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.hooks.hook_registry`

HookRegistry — Registro central de hooks (singleton thread-safe).

## `HookType(Enum)`

Tipos de hooks soportados por el sistema.

## `HookPriority(Enum)`

Prioridad de ejecucion de hooks.

## `HookRegistration`

Registro de un hook en el sistema.

## `HookRegistry`

Registro central de hooks (singleton thread-safe).

### `get\_instance() -> HookRegistry`

Retorna la instancia unica del registro.

### `register(name: str, hook\_type: HookType, priority: HookPriority, func: HookFunc, description: str = '') -> bool`

Registra un nuevo hook en el sistema.

### `unregister(name: str) -> bool`

Elimina un hook del registro.

### `get\_hooks(hook\_type: HookType) -> list[HookRegistration]`

Retorna los hooks de un tipo especifico, ordenados por prioridad.

### `get\_hook(name: str) -> HookRegistration \| None`

Retorna un hook por su nombre.

### `enable(name: str) -> bool`

Habilita un hook previamente registrado.

### `disable(name: str) -> bool`

Deshabilita un hook sin eliminarlo del registro.

### `list\_hooks() -> list[HookRegistration]`

Retorna todos los hooks registrados.

### `count() -> int`

Retorna el numero total de hooks registrados.

### `clear() -> None`

Elimina todos los hooks del registro (solo para testing).
