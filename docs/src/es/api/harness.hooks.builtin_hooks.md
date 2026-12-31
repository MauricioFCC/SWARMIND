<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.hooks.builtin_hooks`

BuiltinHooks — Hooks incorporados del sistema Swarmind.

### `security\_validator\_hook(ctx: HookExecutionContext) -> bool`

PRE\_TOOL CRITICAL: Valida que los argumentos no contengan comandos peligrosos.

**Parámetros:**

- `ctx`: Contexto de ejecucion del hook.

**Retorna:** True si es seguro, False si detecta actividad peligrosa.

### `permission\_checker\_hook(ctx: HookExecutionContext) -> bool`

PRE\_TOOL HIGH: Verifica que el agente tenga permiso para la operacion.

**Parámetros:**

- `ctx`: Contexto de ejecucion del hook.

**Retorna:** True si la operacion esta permitida.

### `audit\_logger\_hook(ctx: HookExecutionContext) -> dict`

POST\_TOOL NORMAL: Registra en bitacora de auditoria las operaciones.

**Parámetros:**

- `ctx`: Contexto de ejecucion del hook.

**Retorna:** Dict con la entrada de auditoria generada.

### `metrics\_collector\_hook(ctx: HookExecutionContext) -> dict`

ON\_NOTIFICATION LOW: Recolecta metricas del sistema.

**Parámetros:**

- `ctx`: Contexto de ejecucion del hook.

**Retorna:** Dict con las metricas recolectadas.

### `register\_builtin\_hooks(registry: HookRegistry \| None = None) -> int`

Registra todos los hooks incorporados del sistema.

**Parámetros:**

- `registry`: Registro donde instalar los hooks. Si es None, usa el default.

**Retorna:** Numero de hooks registrados.
