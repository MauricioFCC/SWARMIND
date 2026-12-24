<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.supply_chain`

supply\_chain.py — SBOM, manifiesto de artefactos y attestation (SP-12).

## `SbomComponent`

Componente bloqueado en ``uv.lock``.

### `to\_dict() -> dict[str, str]`

Serializa el componente.

**Retorna:** Dict con name/version/source.

### `build\_sbom(root: Path) -> dict[str, object]`

Construye un SBOM determinista (sin timestamps).

**Parámetros:**

- `root`: Raíz del repo.

**Retorna:** Dict SBOM con proyecto, dependencias declaradas y componentes fijados.

**Lanza:**

- `ValueError`: Si pyproject falta o es inválido.

### `verify\_sbom(data: Mapping[str, object]) -> list[str]`

Valida la estructura de un SBOM.

**Parámetros:**

- `data`: Dict SBOM.

**Retorna:** Lista de incidencias (vacía si es válido).

### `hash\_file(path: Path) -> str`

sha256 de un archivo en streaming.

**Parámetros:**

- `path`: Archivo existente.

**Retorna:** Hex digest de 64 caracteres.

### `attestation\_digest(files: Mapping[str, object]) -> str`

sha256 canónico del mapa de archivos del manifiesto.

**Parámetros:**

- `files`: Mapa ruta -> metadatos.

**Retorna:** Hex digest de 64 caracteres.

### `build\_manifest(root: Path, directories: Sequence[str]) -> dict[str, object]`

Construye un manifiesto hasheado de los directorios indicados.

**Parámetros:**

- `root`: Raíz del repo.
- `directories`: Directorios relativos a hashear (no vacío).

**Retorna:** Dict con scope, files (sha256+tamaño) y digest.

**Lanza:**

- `ValueError`: Si no hay directorios o alguno no es válido.

### `verify\_manifest(root: Path, manifest: Mapping[str, object]) -> list[str]`

Verifica integridad de los archivos y del digest del manifiesto.

**Parámetros:**

- `root`: Raíz del repo.
- `manifest`: Dict de ``build\_manifest``.

**Retorna:** Lista de incidencias (vacía si todo coincide).

### `forbidden\_binaries(root: Path) -> tuple[str, ...]`

Detecta binarios nativos en el árbol (excluyendo dirs ignorados).

**Parámetros:**

- `root`: Raíz a escanear.

**Retorna:** Tupla ordenada de rutas POSIX relativas con extensión binaria.

### `write\_json(data: Mapping[str, object], path: Path) -> Path`

Escribe un JSON indentado y determinista.

**Parámetros:**

- `data`: Contenido.
- `path`: Destino.

**Retorna:** Ruta escrita.

### `load\_json(path: Path) -> dict[str, object]`

Carga un JSON objeto.

**Parámetros:**

- `path`: Archivo.

**Retorna:** Dict cargado.

**Lanza:**

- `ValueError`: Si no se puede leer o no es un objeto.
