<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.reverse_engineering.triage`

Triaje de artefactos: huella, tipo y estructura sin ejecutar el objetivo.

## `ArtifactInfo`

Resultado del triaje de un artefacto.

### `to\_dict() -> dict[str, Any]`

Serializa el resultado para evidencia/JSON.

### `fingerprint(path: Path) -> ArtifactInfo`

Identifica un artefacto por sus bytes y calcula su SHA-256.

**Parámetros:**

- `path`: Ruta del archivo a inspeccionar.

**Retorna:** ``ArtifactInfo`` con tipo, tamaño, digest y detalles.

**Lanza:**

- `FileNotFoundError`: Si la ruta no es un archivo legible.

### `inventory\_archive(path: Path, limit: int = 200) -> list[dict[str, Any]]`

Lista entradas de un ZIP/TAR sin extraerlas.

**Parámetros:**

- `path`: Archivo comprimido.
- `limit`: Máximo de entradas a listar (anti zip-bomb de metadatos).

**Retorna:** Lista de ``{"name", "size"}``.

**Lanza:**

- `ValueError`: Si el archivo no es ZIP ni TAR.

### `triage\_evidence(path: Path, mode: Mode = Mode.CLEAN\_ROOM) -> Evidence`

Construye la evidencia ``core\_target\_triage`` de un artefacto.
