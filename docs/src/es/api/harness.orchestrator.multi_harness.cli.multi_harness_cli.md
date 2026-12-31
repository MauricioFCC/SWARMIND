<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.multi_harness.cli.multi_harness_cli`

MultiHarnessCLI — Interfaz de linea de comandos para Multi-Harness.

### `cmd\_export(target: str, dry\_run: bool = False, project\_root: Path \| None = None) -> bool`

Exporta la configuracion de Swarmind al runtime destino.

### `cmd\_status(project\_root: Path \| None = None) -> dict[str, Any]`

Muestra el estado de todos los runtimes en el proyecto.

### `cmd\_detect(project\_root: Path \| None = None) -> RuntimeInfo`

Detecta y muestra el runtime activo.

**Parámetros:**

- `project\_root`: Raiz del proyecto.

**Retorna:** RuntimeInfo del runtime detectado.

### `cmd\_validate(project\_root: Path \| None = None) -> bool`

Valida la estructura del proyecto para todos los runtimes.
