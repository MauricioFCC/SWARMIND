<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.module_test_map`

Mapa modulo -> tests basado en el grafo de imports AST (SP-21).

### `module\_name(path: Path, root: Path) -> str`

Convierte una ruta Python en nombre de modulo punteado.

**Parámetros:**

- `path`: Archivo ``.py``.
- `root`: Raiz del repo.

**Retorna:** Nombre tipo ``harness.pkg.mod`` (sin ``\_\_init\_\_`` final).

### `imports\_from\_source(source: str, module: str, \*, is\_package: bool = False) -> set[str]`

Extrae los modulos de ``harness`` importados por un fuente Python.

**Parámetros:**

- `source`: Codigo fuente.
- `module`: Nombre del modulo que contiene el codigo.
- `is\_package`: True si el archivo es ``\_\_init\_\_.py``.

**Retorna:** Nombres de modulo importados (incluye padres de paquete). Una

**Retorna:** sintaxis invalida devuelve vacio con warning.

### `build\_map(root: Path) -> dict[str, Any]`

Construye el mapa completo modulo -> tests por AST imports.

**Parámetros:**

- `root`: Raiz del repo.

**Retorna:** Diccionario JSON estable con ``modules``, ``uncovered`` y ``summary``.

### `load\_baseline(path: Path) -> list[str]`

Carga el baseline de modulos sin cobertura.

**Parámetros:**

- `path`: Ruta del JSON (lista de rutas relativas).

**Retorna:** Lista ordenada; vacia si falta o es invalido.

### `write\_baseline(path: Path, uncovered: Iterable[str]) -> None`

Escribe el baseline ordenado de modulos sin cobertura.

**Parámetros:**

- `path`: Ruta de salida.
- `uncovered`: Rutas relativas de modulos sin cobertura.

### `evaluate\_new(uncovered: Iterable[str], baseline: Iterable[str]) -> list[str]`

Reporta modulos sin cobertura que no estaban en el baseline.

**Parámetros:**

- `uncovered`: Modulos sin cobertura actuales.
- `baseline`: Modulos sin cobertura aceptados.

**Retorna:** Fallos legibles para cada modulo nuevo sin test; vacia si no hay.
