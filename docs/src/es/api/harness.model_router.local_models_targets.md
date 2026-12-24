<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.local_models_targets`

Destinos de I/O de los artefactos derivados de la SSOT local.

### `build\_targets(config: LocalModelsConfig, swap\_path: Path, repo\_path: Path, global\_path: Path) -> dict[Path, str]`

Resuelve el mapa ``destino -> contenido`` derivado de la SSOT.

### `check\_targets(targets: Mapping[Path, str]) -> list[str]`

Inconsistencias entre el render y disco (vacio = sincronizado).

### `write\_targets(targets: Mapping[Path, str]) -> list[Path]`

Escribe los destinos (creando directorios padre) con fin de linea LF.
