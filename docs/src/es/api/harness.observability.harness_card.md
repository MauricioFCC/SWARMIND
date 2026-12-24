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

**Retorna:** Dict JSON-ready.

### `compute\_card\_id(card: HarnessCard) -> str`

sha256 del contenido base (sin mutaciones).

**Parámetros:**

- `card`: Tarjeta.

**Retorna:** Hex digest de 64 caracteres.

### `build\_card(model: str, \*, repo\_commit: str = '', harness\_version: str = '', limits: dict[str, int] \| None = None, mcp\_servers: tuple[str, ...] \| list[str] = (), root: Path \| None = None) -> HarnessCard`

Construye la tarjeta del run.

**Parámetros:**

- `model`: Modelo usado.
- `repo\_commit`: Commit (vacío = detectar con git).
- `harness\_version`: Versión (vacía = leer de pyproject).
- `limits`: Límites explícitos del modelo.
- `mcp\_servers`: Servidores MCP.
- `root`: Raíz del repo.

**Retorna:** ``HarnessCard`` con ``card\_id`` calculado.

### `add\_mutation(card: HarnessCard, target: str, before\_sha: str, after\_sha: str, at: str \| None = None) -> HarnessCard`

Añade una mutación al journal (no cambia ``card\_id``).

**Parámetros:**

- `card`: Tarjeta.
- `target`: Artefacto mutado.
- `before\_sha`: Hash antes.
- `after\_sha`: Hash después.
- `at`: Timestamp ISO (por defecto ahora).

**Retorna:** Nueva tarjeta con la mutación.

### `verify\_card(data: object) -> list[str]`

Valida una tarjeta dict contra el schema.

**Parámetros:**

- `data`: Dict cargado de HARNESS.json.

**Retorna:** Lista de errores (vacía si es válida).

### `write\_card(card: HarnessCard, path: Path) -> Path`

Escribe la tarjeta como JSON.

**Parámetros:**

- `card`: Tarjeta.
- `path`: Destino.

**Retorna:** Ruta escrita.

### `load\_card(path: Path) -> HarnessCard`

Carga y valida una tarjeta.

**Parámetros:**

- `path`: Archivo JSON.

**Retorna:** Tarjeta reconstruida.

**Lanza:**

- `ValueError`: Si el archivo no cumple el schema.
