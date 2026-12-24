<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.silent_except`

Detección AST de excepciones silenciosas (ERR: sin ``except`` mudo).

## `SilentExceptFinding`

Un handler ``except`` silencioso localizado en el código.

### `scan\_source(source: str, path: str = '<string>') -> list[SilentExceptFinding]`

Escanea código fuente y devuelve sus handlers silenciosos.

### `iter\_python\_files(targets: Sequence[str \| Path], \*, root: Path, skip\_tests: bool = True) -> list[Path]`

Lista archivos ``.py`` escaneables bajo ``targets``.

### `scan\_paths(targets: Sequence[str \| Path] = ('harness', 'scripts'), \*, root: Path \| None = None, skip\_tests: bool = True) -> list[SilentExceptFinding]`

Escanea archivos ``.py`` y devuelve todos los handlers silenciosos.

### `count\_by\_kind(findings: Iterable[SilentExceptFinding]) -> dict[str, int]`

Cuenta hallazgos por tipo con las claves de ``SILENT\_KINDS``.

### `evaluate(counts: Mapping[str, int], baseline: Mapping[str, int]) -> list[str]`

Compara conteos contra el baseline; solo reporta incrementos.

### `load\_baseline(path: Path) -> dict[str, int]`

Lee el baseline JSON de conteos (vacío si no existe o está corrupto).

### `write\_baseline(path: Path, counts: Mapping[str, int]) -> None`

Escribe el baseline JSON ordenado de forma determinista.
