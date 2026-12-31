<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.local_models_targets`

Destinos de I/O de los artefactos derivados de la SSOT local.

### `build\_targets(config: LocalModelsConfig, swap\_path: Path, repo\_path: Path, global\_path: Path) -> dict[Path, str]`

Resuelve el mapa ``destino -> contenido`` derivado de la SSOT.

**Parámetros:**

- `config`: SSOT validada.
- `swap\_path`: Destino del YAML de llama-swap.
- `repo\_path`: Destino del ``.opencode/opencode.json`` del repo.
- `global\_path`: Destino del ``opencode.jsonc`` global del usuario.

**Retorna:** Dict ordenado destino -> texto esperado.

### `check\_targets(targets: Mapping[Path, str]) -> list[str]`

Inconsistencias entre el render y disco (vacio = sincronizado).

**Parámetros:**

- `targets`: Mapa destino -> contenido esperado.

**Retorna:** Lista de mensajes ``AUSENTE``/``DESINCRONIZADO``; vacia si todo coincide.

### `write\_targets(targets: Mapping[Path, str]) -> list[Path]`

Escribe los destinos (creando directorios padre) con fin de linea LF.

**Parámetros:**

- `targets`: Mapa destino -> contenido a escribir. El contenido debe usar
``\n`` (se escribe con ``newline="\n"`` para no introducir CRLF).

**Retorna:** Lista de rutas escritas, en orden de iteracion.
