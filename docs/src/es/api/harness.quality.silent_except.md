<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.silent_except`

Detección AST de excepciones silenciosas (ERR: sin ``except`` mudo).

## `SilentExceptFinding`

Un handler ``except`` silencioso localizado en el código.

### `scan\_source(source: str, path: str = '<string>') -> list[SilentExceptFinding]`

Escanea código fuente y devuelve sus handlers silenciosos.

**Parámetros:**

- `source`: Contenido del archivo Python.
- `path`: Etiqueta de ruta para los hallazgos.

**Retorna:** Hallazgos ordenados por línea. Si el archivo no parsea se registra un

**Retorna:** warning y se devuelve una lista vacía (otros gates reportan sintaxis).

### `iter\_python\_files(targets: Sequence[str \| Path], \*, root: Path, skip\_tests: bool = True) -> list[Path]`

Lista archivos ``.py`` escaneables bajo ``targets``.

**Parámetros:**

- `targets`: Rutas a recorrer (archivo o directorio, relativas o absolutas).
- `root`: Raíz para resolver rutas relativas.
- `skip\_tests`: Si True omite directorios ``tests`` y ``SKIP\_DIRS``.

**Retorna:** Rutas ordenadas y sin duplicados.

### `scan\_paths(targets: Sequence[str \| Path] = ('harness', 'scripts'), \*, root: Path \| None = None, skip\_tests: bool = True) -> list[SilentExceptFinding]`

Escanea archivos ``.py`` y devuelve todos los handlers silenciosos.

**Parámetros:**

- `targets`: Rutas a escanear (por defecto ``harness`` y ``scripts``).
- `root`: Raíz del repo; ``None`` usa el directorio actual.
- `skip\_tests`: Si True excluye directorios llamados ``tests``.

**Retorna:** Hallazgos con ruta POSIX relativa a ``root``.

### `count\_by\_kind(findings: Iterable[SilentExceptFinding]) -> dict[str, int]`

Cuenta hallazgos por tipo con las claves de ``SILENT\_KINDS``.

**Parámetros:**

- `findings`: Hallazgos del escáner.

**Retorna:** Mapa ``tipo -> conteo`` ordenado (incluye tipos con conteo 0).

### `evaluate(counts: Mapping[str, int], baseline: Mapping[str, int]) -> list[str]`

Compara conteos contra el baseline; solo reporta incrementos.

**Parámetros:**

- `counts`: Conteos actuales por tipo.
- `baseline`: Conteos aceptados por tipo.

**Retorna:** Lista de fallos legibles (vacía si no hay regresiones).

### `load\_baseline(path: Path) -> dict[str, int]`

Lee el baseline JSON de conteos (vacío si no existe o está corrupto).

**Parámetros:**

- `path`: Ruta del archivo JSON del baseline.

**Retorna:** Mapa ``tipo -> conteo``; ``{}`` si falta o no es JSON válido.

### `write\_baseline(path: Path, counts: Mapping[str, int]) -> None`

Escribe el baseline JSON ordenado de forma determinista.

**Parámetros:**

- `path`: Ruta de salida del baseline.
- `counts`: Mapa ``tipo -> conteo`` a persistir.
