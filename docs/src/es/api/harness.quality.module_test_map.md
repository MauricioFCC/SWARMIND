<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.module_test_map`

Mapa modulo -> tests basado en el grafo de imports AST (SP-21).

### `module\_name(path: Path, root: Path) -> str`

Convierte una ruta Python en nombre de modulo punteado.

### `imports\_from\_source(source: str, module: str, \*, is\_package: bool = False) -> set[str]`

Extrae los modulos de ``harness`` importados por un fuente Python.

### `build\_map(root: Path) -> dict[str, Any]`

Construye el mapa completo modulo -> tests por AST imports.

### `load\_baseline(path: Path) -> list[str]`

Carga el baseline de modulos sin cobertura.

### `write\_baseline(path: Path, uncovered: Iterable[str]) -> None`

Escribe el baseline ordenado de modulos sin cobertura.

### `evaluate\_new(uncovered: Iterable[str], baseline: Iterable[str]) -> list[str]`

Reporta modulos sin cobertura que no estaban en el baseline.
