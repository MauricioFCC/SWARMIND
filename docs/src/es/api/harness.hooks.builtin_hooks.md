<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.hooks.builtin_hooks`

BuiltinHooks — Hooks incorporados del sistema Swarmind.

### `security\_validator\_hook(ctx: HookExecutionContext) -> bool`

PRE\_TOOL CRITICAL: Valida que los argumentos no contengan comandos peligrosos.

### `permission\_checker\_hook(ctx: HookExecutionContext) -> bool`

PRE\_TOOL HIGH: Verifica que el agente tenga permiso para la operacion.

### `audit\_logger\_hook(ctx: HookExecutionContext) -> dict`

POST\_TOOL NORMAL: Registra en bitacora de auditoria las operaciones.

### `metrics\_collector\_hook(ctx: HookExecutionContext) -> dict`

ON\_NOTIFICATION LOW: Recolecta metricas del sistema.

### `register\_builtin\_hooks(registry: HookRegistry \| None = None) -> int`

Registra todos los hooks incorporados del sistema.
