<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.ide_adapter`

IDEAdapter — Fachada de compatibilidad multi-harness.

## `IDESupport`

Describe el soporte de configuracion para un IDE especifico.

## `IDEAdapter`

Adaptador multi-harness — Fachada que delega en Multi-Harness Layer.

### `detect\_ides() -> list[str]`

Detecta que IDEs tienen configuracion presente en el proyecto.

### `export\_agents(target\_ide: str, dry\_run: bool = False) -> bool`

Exporta los agentes Swarmind al formato del IDE destino.

### `export\_all(dry\_run: bool = False) -> dict[str, bool]`

Exporta la configuracion a todos los runtimes soportados.

### `get\_supported\_ides() -> list[IDESupport]`

Retorna la lista completa de IDEs soportados.

### `detect\_runtime() -> RuntimeInfo`

Detecta el runtime activo actualmente.

### `validate() -> bool`

Valida la estructura del proyecto para todos los runtimes.
