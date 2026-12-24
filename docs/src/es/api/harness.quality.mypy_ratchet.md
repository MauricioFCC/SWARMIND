<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.mypy_ratchet`

Ratchet de deuda de tipos mypy por paquete (SP-15).

### `package\_for(path: str) -> str`

Deriva la clave ``harness/<paquete>`` de una ruta de mypy.

**Parámetros:**

- `path`: Ruta reportada por mypy (con ``/`` o ``\``).

**Retorna:** ``harness/<paquete>`` o ``harness/\_root`` para modulos raiz; cadena

**Retorna:** vacia si la ruta no pertenece a ``harness/``.

### `parse\_errors(output: str) -> dict[str, int]`

Cuenta errores mypy por paquete a partir de su salida.

**Parámetros:**

- `output`: Salida combinada de mypy (stdout + stderr).

**Retorna:** Mapa ordenado paquete -> numero de errores. Las rutas fuera de

**Retorna:** ``harness/`` se ignoran.

### `parse\_version(output: str) -> str`

Extrae la version de mypy de la salida de ``mypy --version``.

**Parámetros:**

- `output`: Texto tipo ``mypy 2.3.1 (compiled: yes)``.

**Retorna:** Version ``X.Y`` o ``X.Y.Z``; vacia si no se reconoce.

### `locked\_version(lock\_path: Path) -> str`

Lee la version de mypy fijada en ``uv.lock``.

**Parámetros:**

- `lock\_path`: Ruta del ``uv.lock``.

**Retorna:** Version fijada o cadena vacia si no aparece o el lock es ilegible.

### `load\_baseline(path: Path) -> tuple[dict[str, int], str]`

Carga el baseline de mypy (conteos y version de mypy).

**Parámetros:**

- `path`: Ruta del JSON de baseline.

**Retorna:** ``(counts, mypy\_version)``. Sin archivo o invalido devuelve

**Retorna:** ``({}, "")``.

### `write\_baseline(path: Path, counts: Mapping[str, int], mypy\_version: str) -> None`

Escribe el baseline de mypy con conteos ordenados y version.

**Parámetros:**

- `path`: Ruta de salida.
- `counts`: Conteos actuales por paquete.
- `mypy\_version`: Version de mypy con la que se genero.

### `evaluate(counts: Mapping[str, int], baseline: Mapping[str, int], \*, current\_version: str = '', baseline\_version: str = '') -> list[str]`

Evalua regresiones de errores mypy y drift de version.

**Parámetros:**

- `counts`: Conteos actuales por paquete.
- `baseline`: Conteos aceptados por paquete.
- `current\_version`: Version de mypy instalada.
- `baseline\_version`: Version registrada al generar el baseline.

**Retorna:** Lista de fallos; vacia si no hay regresiones ni drift de version.
