<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.self_update.install`

Auto-actualizacion de la instalacion GLOBAL de opencode (copia sin ``.git``).

## `InstallStamp`

Sello de la copia instalada: de donde vino y en que commit esta.

### `to\_dict() -> dict[str, str \| int]`

Serializa el sello al formato JSON versionado.

## `InstallCheck`

Estado de la copia instalada frente al remoto (sin mutar nada).

## `InstallResult`

Resultado de ``apply\_install`` (nunca lanza).

### `stamp\_path(install\_dir: Path) -> Path`

Ruta del sello de instalacion (``.swarmind/install.json``).

**Parámetros:**

- `install\_dir`: Directorio de la instalacion global.

**Retorna:** Ruta del JSON del sello.

### `read\_stamp(install\_dir: Path) -> InstallStamp \| None`

Lee el sello (``None`` si falta, esta corrupto o es de otro formato).

**Parámetros:**

- `install\_dir`: Directorio de la instalacion global.

**Retorna:** Sello valido o ``None`` (nunca lanza).

### `write\_stamp(install\_dir: Path, stamp: InstallStamp) -> Path`

Escribe el sello en ``<install\_dir>/.swarmind/install.json``.

**Parámetros:**

- `install\_dir`: Directorio de la instalacion global.
- `stamp`: Sello a persistir.

**Retorna:** Ruta del sello escrito.

**Lanza:**

- `OSError`: Si no se puede crear el directorio o escribir el archivo.

### `stamp\_from\_repo(repo: Path, run\_git: RunGit \| None = None) -> InstallStamp \| None`

Construye el sello leyendo origen/rama/commit del clon fuente.

**Parámetros:**

- `repo`: Raiz del clon SWARMIND (con ``.git``).
- `run\_git`: Runner DI (default: git real).

**Retorna:** Sello listo para escribir, o ``None`` si no hay origin/commit/rama.

### `check\_install(install\_dir: Path, run\_git: RunGit \| None = None) -> InstallCheck`

Compara el sello de la copia instalada contra el tip remoto.

**Parámetros:**

- `install\_dir`: Directorio de la instalacion global.
- `run\_git`: Runner DI (default: git real).

**Retorna:** ``InstallCheck`` con estado (nunca lanza).

### `apply\_install(install\_dir: Path, \*, run\_git: RunGit \| None = None, python: str \| None = None) -> InstallResult`

Aplica el update de la copia instalada clonando el remoto.

**Parámetros:**

- `install\_dir`: Directorio de la instalacion global.
- `run\_git`: Runner DI (default: git real).
- `python`: Interprete para el sync (default: ``sys.executable``).

**Retorna:** ``InstallResult`` con ``action`` en

**Retorna:** ``updated\|up\_to\_date\|no\_stamp\|offline\|no\_git\|failed`` (nunca lanza).

### `install\_notice(install\_dir: Path, \*, cooldown\_hours: float = 24.0, run\_git: RunGit \| None = None) -> str \| None`

Aviso de update con cooldown para la copia instalada.

**Parámetros:**

- `install\_dir`: Directorio de la instalacion global.
- `cooldown\_hours`: Horas entre comprobaciones (``0`` anula el rate-limit).
- `run\_git`: Runner DI (default: git real).

**Retorna:** Mensaje a mostrar o ``None`` (al dia, degradado, sin sello o cooldown).
