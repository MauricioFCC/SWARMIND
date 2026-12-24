<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.feature_map`

feature\_map.py — Mapa de features ejecutable y evidencia estructurada.

## `Feature`

Feature verificable de SWARMIND.

## `EvidenceBundle`

Evidencia de una ejecución de feature.

### `run\_feature(feature: Feature, runner: Runner \| None = None, cwd: Path \| None = None) -> EvidenceBundle`

Ejecuta una feature y devuelve su evidencia.

**Parámetros:**

- `feature`: Feature a ejecutar.
- `runner`: Runner inyectable (tests); None usa subprocess.
- `cwd`: Directorio de trabajo.

**Retorna:** ``EvidenceBundle`` con ``ok`` calculado contra ``expected\_exit``.

### `find\_feature(features: Sequence[Feature], feature\_id: str) -> Feature \| None`

Busca una feature por id.

**Parámetros:**

- `features`: Features disponibles.
- `feature\_id`: Id buscado.

**Retorna:** La feature o ``None`` si no existe.

### `load\_feature\_map(path: str \| Path) -> tuple[Feature, ...]`

Carga y valida un mapa de features desde JSON.

**Parámetros:**

- `path`: Ruta del JSON.

**Retorna:** Features validadas.

**Lanza:**

- `ValueError`: Si el archivo no es legible/JSON, está vacío, hay ids
duplicados o comandos vacíos (WHAT/WHY/WHERE).

### `default\_feature\_map() -> tuple[Feature, ...]`

Mapa por defecto: features de solo lectura del harness.

**Retorna:** Features verificables sin efectos secundarios.

### `render\_evidence(bundles: Sequence[EvidenceBundle]) -> str`

Renderiza la evidencia como markdown determinista.

**Parámetros:**

- `bundles`: Evidencia a renderizar (se ordena por ``feature\_id``).

**Retorna:** Markdown sin fecha, hora, host ni rutas personales (revisión ciega).
