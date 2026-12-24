<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.feature_map`

feature\_map.py — Mapa de features ejecutable y evidencia estructurada.

## `Feature`

Feature verificable de SWARMIND.

## `EvidenceBundle`

Evidencia de una ejecución de feature.

### `run\_feature(feature: Feature, runner: Runner \| None = None, cwd: Path \| None = None) -> EvidenceBundle`

Ejecuta una feature y devuelve su evidencia.

### `find\_feature(features: Sequence[Feature], feature\_id: str) -> Feature \| None`

Busca una feature por id.

### `load\_feature\_map(path: str \| Path) -> tuple[Feature, ...]`

Carga y valida un mapa de features desde JSON.

### `default\_feature\_map() -> tuple[Feature, ...]`

Mapa por defecto: features de solo lectura del harness.

### `render\_evidence(bundles: Sequence[EvidenceBundle]) -> str`

Renderiza la evidencia como markdown determinista.
