<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.plugins.tools.example_tool`

Example tools demonstrating the plugin pattern.

## `GreeterTool(PluginBase)`

Plugin de ejemplo con ciclo de vida Cordis (load/unload/events).

### `execute(name: str = 'Mundo', \*\*kwargs) -> str`

_Sin docstring._

### `on\_load(ctx: Any) -> None`

Hook de carga: notifica la activacion del plugin.

### `on\_unload(ctx: Any) -> None`

Hook de descarga: notifica la desactivacion del plugin.

### `events() -> tuple[str, ...]`

Eventos a los que suscribirse (se activa con tool/loaded).

### `on\_tool\_loaded(event: Any) -> None`

Handler del evento tool/loaded: notifica la llegada del evento.

## `EchoTool(PluginBase)`

Plugin sin hooks de ciclo de vida: usa defaults no-op de PluginBase.

### `execute(text: str = '', \*\*kwargs) -> str`

_Sin docstring._
