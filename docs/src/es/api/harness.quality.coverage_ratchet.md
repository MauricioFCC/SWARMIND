<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.coverage_ratchet`

Ratchet de cobertura por paquete sobre el JSON de coverage.py (SP-16).

### `package\_for(path: str) -> str`

Deriva ``harness/<paquete>`` de una ruta del reporte de cobertura.

### `aggregate(files: Mapping[str, Any]) -> dict[str, float]`

Agrega cobertura porcentual por paquete a partir de ``files``.

### `load\_report(path: Path) -> dict[str, Any]`

Lee y valida el JSON de cobertura generado por coverage.py.

### `load\_baseline(path: Path) -> dict[str, float]`

Carga el baseline de cobertura por paquete.

### `write\_baseline(path: Path, counts: Mapping[str, float]) -> None`

Escribe el baseline de cobertura de forma determinista.

### `evaluate(current: Mapping[str, float], baseline: Mapping[str, float]) -> list[str]`

Compara porcentajes de cobertura contra el baseline.
