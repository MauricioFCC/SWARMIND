<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.hooks.hook_manager`

HookManager — Orquestador central de hooks.

## `HookResultStatus(Enum)`

Estado del resultado de ejecucion de un hook.

## `HookResult`

Resultado de la ejecucion de un hook individual.

## `HookExecutionContext`

Contexto de ejecucion compartido entre hooks.

## `HookManager`

Orquestador central de hooks.

### `execute\_pre\_tool(tool\_name: str, tool\_args: dict[str, Any] \| None = None) -> list[HookResult]`

Ejecuta todos los hooks PRE\_TOOL registrados.

### `execute\_post\_tool(tool\_name: str, tool\_result: Any = None, tool\_args: dict[str, Any] \| None = None) -> list[HookResult]`

Ejecuta todos los hooks POST\_TOOL registrados.

### `execute\_on\_edit(file\_path: str, metadata: dict[str, Any] \| None = None) -> list[HookResult]`

Ejecuta todos los hooks ON\_EDIT registrados.

### `execute\_on\_notification(notification\_type: str, data: dict[str, Any] \| None = None) -> list[HookResult]`

Ejecuta todos los hooks ON\_NOTIFICATION registrados.

### `has\_blocked(results: list[HookResult]) -> bool`

Verifica si algun hook bloqueo la operacion.

### `has\_errors(results: list[HookResult]) -> bool`

Verifica si algun hook tuvo errores.
