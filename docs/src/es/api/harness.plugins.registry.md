<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.plugins.registry`

Tool Registry — Auto-discovery via import-time registration.

## `PluginBase`

Base class for all plugins.

### `execute(\*\*kwargs) -> Any`

_Sin docstring._

### `on\_load(ctx: Any) -> None`

Hook de ciclo de vida invocado al cargar el plugin.

### `on\_unload(ctx: Any) -> None`

Hook de ciclo de vida invocado al descargar el plugin.

### `events() -> tuple[str, ...]`

Eventos del EventBus a los que el plugin desea suscribirse.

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

### `unload\_all(ctx: Any = None) -> int`

Descarga todos los plugins vivos.

### `list\_tools() -> list[dict[str, Any]]`

_Sin docstring._

### `get\_stats() -> dict[str, Any]`

_Sin docstring._
