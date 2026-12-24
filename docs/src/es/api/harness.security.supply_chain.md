<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.supply_chain`

supply\_chain.py — SBOM, manifiesto de artefactos y attestation (SP-12).

## `SbomComponent`

Componente bloqueado en ``uv.lock``.

### `to\_dict() -> dict[str, str]`

Serializa el componente.

### `build\_sbom(root: Path) -> dict[str, object]`

Construye un SBOM determinista (sin timestamps).

### `verify\_sbom(data: Mapping[str, object]) -> list[str]`

Valida la estructura de un SBOM.

### `hash\_file(path: Path) -> str`

sha256 de un archivo en streaming.

### `attestation\_digest(files: Mapping[str, object]) -> str`

sha256 canónico del mapa de archivos del manifiesto.

### `build\_manifest(root: Path, directories: Sequence[str]) -> dict[str, object]`

Construye un manifiesto hasheado de los directorios indicados.

### `verify\_manifest(root: Path, manifest: Mapping[str, object]) -> list[str]`

Verifica integridad de los archivos y del digest del manifiesto.

### `forbidden\_binaries(root: Path) -> tuple[str, ...]`

Detecta binarios nativos en el árbol (excluyendo dirs ignorados).

### `write\_json(data: Mapping[str, object], path: Path) -> Path`

Escribe un JSON indentado y determinista.

### `load\_json(path: Path) -> dict[str, object]`

Carga un JSON objeto.
