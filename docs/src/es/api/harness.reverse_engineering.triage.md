<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.reverse_engineering.triage`

Triaje de artefactos: huella, tipo y estructura sin ejecutar el objetivo.

## `ArtifactInfo`

Resultado del triaje de un artefacto.

### `to\_dict() -> dict[str, Any]`

Serializa el resultado para evidencia/JSON.

### `fingerprint(path: Path) -> ArtifactInfo`

Identifica un artefacto por sus bytes y calcula su SHA-256.

### `inventory\_archive(path: Path, limit: int = 200) -> list[dict[str, Any]]`

Lista entradas de un ZIP/TAR sin extraerlas.

### `triage\_evidence(path: Path, mode: Mode = Mode.CLEAN\_ROOM) -> Evidence`

Construye la evidencia ``core\_target\_triage`` de un artefacto.
