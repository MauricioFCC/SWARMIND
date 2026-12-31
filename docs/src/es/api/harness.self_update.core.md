<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.self_update.core`

Auto-actualizacion desde remoto anti-reversion (spec specs/self-update.md).

## `UpdateError(Exception)`

Error fatal de la capa de auto-actualizacion (sin fuente version).

## `CheckState(Enum)`

Estado inmutable del repo local respecto al remoto.

## `Action(Enum)`

Accion efectuada (o bloqueada) por apply\_update.

## `GitResult`

Resultado inmutable de una invocacion de git.

## `UpdateCheck`

Estado del repo local vs remoto (resultado de check\_remote).

## `UpdateResult`

Resultado inmutable de apply\_update.

### `default\_run\_git(args: list[str] \| tuple[str, ...], cwd: Path, timeout: int = \_DEFAULT\_TIMEOUT) -> GitResult`

Ejecuta git SIN shell; code=127 si el binario falta (0 shell injection).

### `parse\_version(repo: Path, run\_git: RunGit \| None = None) -> tuple[int, ...]`

Version semver del repo: pyproject.toml > git describe --tags.

**Parámetros:**

- `repo`: Raiz del repositorio local.
- `run\_git`: Runner DI (default: git real via subprocess).

**Retorna:** Tupla numerica comparable, p. ej. (0, 2, 0).

**Lanza:**

- `UpdateError`: sin pyproject.version y git describe sin tag util.

### `check\_remote(repo: Path, remote: str = 'origin', branch: str \| None = None, run\_git: RunGit \| None = None) -> UpdateCheck`

Fetch solo-lectura del remoto y clasificacion de estado (sin excepcion).

**Parámetros:**

- `repo`: Raiz del repositorio local.
- `remote`: Nombre del remote git (default origin).
- `branch`: Rama objetivo (default: rama actual del repo).
- `run\_git`: Runner DI para tests sin red.

**Retorna:** UpdateCheck con estado, contadores behind/ahead y versiones.

### `apply\_update(check: UpdateCheck, \*, repo: Path, log\_path: Path, run\_git: RunGit \| None = None, allow\_downgrade: bool = False, downgrade\_justification: str = '') -> UpdateResult`

Aplica el update con guards anti-reversion + WAL de log (spec).
