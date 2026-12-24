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

**Retorna:** Instancia de HookRegistry.

### `register(name: str, hook\_type: HookType, priority: HookPriority, func: HookFunc, description: str = '') -> bool`

Registra un nuevo hook en el sistema.

**Parámetros:**

- `name`: Nombre unico del hook.
- `hook\_type`: Tipo de hook (PRE\_TOOL, POST\_TOOL, etc.).
- `priority`: Prioridad de ejecucion.
- `func`: Funcion a ejecutar cuando se dispare el hook.
- `description`: Descripcion del proposito del hook.

**Retorna:** True si se registro exitosamente, False si ya existe un hook

**Retorna:** con el mismo nombre.

### `unregister(name: str) -> bool`

Elimina un hook del registro.

**Parámetros:**

- `name`: Nombre del hook a eliminar.

**Retorna:** True si se elimino exitosamente, False si no existia.

### `get\_hooks(hook\_type: HookType) -> list[HookRegistration]`

Retorna los hooks de un tipo especifico, ordenados por prioridad.

**Parámetros:**

- `hook\_type`: Tipo de hook a consultar.

**Retorna:** Lista de HookRegistration ordenada por prioridad (CRITICAL primero).

### `get\_hook(name: str) -> HookRegistration \| None`

Retorna un hook por su nombre.

**Parámetros:**

- `name`: Nombre del hook.

**Retorna:** HookRegistration o None si no existe.

### `enable(name: str) -> bool`

Habilita un hook previamente registrado.

**Parámetros:**

- `name`: Nombre del hook a habilitar.

**Retorna:** True si se habilito exitosamente.

### `disable(name: str) -> bool`

Deshabilita un hook sin eliminarlo del registro.

**Parámetros:**

- `name`: Nombre del hook a deshabilitar.

**Retorna:** True si se deshabilito exitosamente.

### `list\_hooks() -> list[HookRegistration]`

Retorna todos los hooks registrados.

**Retorna:** Lista completa de HookRegistration.

### `count() -> int`

Retorna el numero total de hooks registrados.

**Retorna:** Cantidad de hooks.

### `clear() -> None`

Elimina todos los hooks del registro (solo para testing).
