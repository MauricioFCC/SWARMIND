<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.plugins.registry`

Tool Registry — Auto-discovery via import-time registration.

## `PluginBase`

Base class for all plugins.

### `execute(\*\*kwargs) -> Any`

_Sin docstring._

### `on\_load(ctx: Any) -> None`

Hook de ciclo de vida invocado al cargar el plugin.

**Parámetros:**

- `ctx`: Contexto compartido (EventBus, config, etc.). Puede ser None.

**Retorna:** None. No-op por defecto para compatibilidad con plugins existentes.

### `on\_unload(ctx: Any) -> None`

Hook de ciclo de vida invocado al descargar el plugin.

**Parámetros:**

- `ctx`: Contexto compartido. Puede ser None.

**Retorna:** None. No-op por defecto para compatibilidad con plugins existentes.

### `events() -> tuple[str, ...]`

Eventos del EventBus a los que el plugin desea suscribirse.

**Retorna:** Tupla de nombres de evento (p. ej. ("tool/run",)). Default ().

## `ToolRegistry`

Central tool registry with auto-discovery y ciclo de vida de plugins.

### `register(name: str \| None = None) -> Callable`

Decorator to register a tool.

### `get(name: str) -> PluginBase \| None`

Get a tool instance by name.

### `discover\_all(path: str \| None = None) -> int`

Auto-discover tools by importing all .py files.

### `load\_all(ctx: Any = None) -> int`

Instancia y activa todos los plugins descubiertos.

**Parámetros:**

- `ctx`: Contexto compartido para on\_load. Puede ser None.

**Retorna:** Numero de plugins cargados en esta llamada.

### `unload\_all(ctx: Any = None) -> int`

Descarga todos los plugins vivos.

**Parámetros:**

- `ctx`: Contexto compartido para on\_unload. Puede ser None.

**Retorna:** Numero de plugins descargados en esta llamada.

### `list\_tools() -> list[dict[str, Any]]`

_Sin docstring._

### `get\_stats() -> dict[str, Any]`

_Sin docstring._
