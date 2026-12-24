<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.mypy_ratchet`

Ratchet de deuda de tipos mypy por paquete (SP-15).

### `package\_for(path: str) -> str`

Deriva la clave ``harness/<paquete>`` de una ruta de mypy.

### `parse\_errors(output: str) -> dict[str, int]`

Cuenta errores mypy por paquete a partir de su salida.

### `parse\_version(output: str) -> str`

Extrae la version de mypy de la salida de ``mypy --version``.

### `locked\_version(lock\_path: Path) -> str`

Lee la version de mypy fijada en ``uv.lock``.

### `load\_baseline(path: Path) -> tuple[dict[str, int], str]`

Carga el baseline de mypy (conteos y version de mypy).

### `write\_baseline(path: Path, counts: Mapping[str, int], mypy\_version: str) -> None`

Escribe el baseline de mypy con conteos ordenados y version.

### `evaluate(counts: Mapping[str, int], baseline: Mapping[str, int], \*, current\_version: str = '', baseline\_version: str = '') -> list[str]`

Evalua regresiones de errores mypy y drift de version.
