<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.coverage_ratchet`

Ratchet de cobertura por paquete sobre el JSON de coverage.py (SP-16).

### `package\_for(path: str) -> str`

Deriva ``harness/<paquete>`` de una ruta del reporte de cobertura.

**Parámetros:**

- `path`: Ruta del archivo (``/`` o ``\``).

**Retorna:** Clave del paquete o cadena vacia si la ruta no esta bajo ``harness/``.

### `aggregate(files: Mapping[str, Any]) -> dict[str, float]`

Agrega cobertura porcentual por paquete a partir de ``files``.

**Parámetros:**

- `files`: Mapa archivo -> entrada con ``summary`` (formato coverage.py).

**Retorna:** Mapa ordenado paquete -> porcentaje cubierto.

### `load\_report(path: Path) -> dict[str, Any]`

Lee y valida el JSON de cobertura generado por coverage.py.

**Parámetros:**

- `path`: Ruta del reporte ``coverage.json``.

**Retorna:** Diccionario del reporte con clave ``files``.

**Lanza:**

- `ValueError`: Si el archivo falta o no es JSON valido.
- `TypeError`: Si el JSON no es un objeto con clave ``files`` de tipo dict.

### `load\_baseline(path: Path) -> dict[str, float]`

Carga el baseline de cobertura por paquete.

**Parámetros:**

- `path`: Ruta del baseline JSON.

**Retorna:** Mapa paquete -> porcentaje; vacio si falta o es invalido.

### `write\_baseline(path: Path, counts: Mapping[str, float]) -> None`

Escribe el baseline de cobertura de forma determinista.

**Parámetros:**

- `path`: Ruta de salida.
- `counts`: Porcentajes por paquete.

### `evaluate(current: Mapping[str, float], baseline: Mapping[str, float]) -> list[str]`

Compara porcentajes de cobertura contra el baseline.

**Parámetros:**

- `current`: Cobertura actual por paquete.
- `baseline`: Cobertura aceptada por paquete.

**Retorna:** Lista de fallos legibles; vacia si no hay regresiones.
