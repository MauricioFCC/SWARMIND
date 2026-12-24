<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.observability.harness_card`

harness\_card.py — Harness Card (HARNESS.json) versionado por run (SP-01).

## `Component`

Componente del harness.

## `Mutation`

Mutación intra-run de un artefacto (skill, config, tool).

## `HarnessCard`

Tarjeta del run.

### `to\_dict() -> dict[str, object]`

Serializa la tarjeta.

### `compute\_card\_id(card: HarnessCard) -> str`

sha256 del contenido base (sin mutaciones).

### `build\_card(model: str, \*, repo\_commit: str = '', harness\_version: str = '', limits: dict[str, int] \| None = None, mcp\_servers: tuple[str, ...] \| list[str] = (), root: Path \| None = None) -> HarnessCard`

Construye la tarjeta del run.

### `add\_mutation(card: HarnessCard, target: str, before\_sha: str, after\_sha: str, at: str \| None = None) -> HarnessCard`

Añade una mutación al journal (no cambia ``card\_id``).

### `verify\_card(data: object) -> list[str]`

Valida una tarjeta dict contra el schema.

### `write\_card(card: HarnessCard, path: Path) -> Path`

Escribe la tarjeta como JSON.

### `load\_card(path: Path) -> HarnessCard`

Carga y valida una tarjeta.
