<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.cli_contract`

cli\_contract.py — Contrato de CLI para agentes (cli-for-agent, Cursor).

## `Severity(str, Enum)`

Gravedad del hallazgo.

## `CliIssue`

Hallazgo del contrato de CLI.

### `audit\_text(path: str, text: str) -> list[CliIssue]`

Audita el texto de un script.

**Parámetros:**

- `path`: Ruta usada en el hallazgo.
- `text`: Contenido del script.

**Retorna:** Hallazgos en orden estable.

### `audit\_paths(paths: Iterable[Path \| str]) -> list[CliIssue]`

Audita archivos/directorios.

**Parámetros:**

- `paths`: Rutas a auditar.

**Retorna:** Hallazgos ordenados.

### `has\_errors(issues: Sequence[CliIssue]) -> bool`

Indica si hay hallazgos ``ERROR``.

**Parámetros:**

- `issues`: Hallazgos.

**Retorna:** True si alguno es ERROR.

### `render(issues: Sequence[CliIssue]) -> str`

Renderiza los hallazgos como líneas legibles.

**Parámetros:**

- `issues`: Hallazgos.

**Retorna:** Texto (vacío si no hay).
