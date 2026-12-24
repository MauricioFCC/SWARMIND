<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.self_update.notice`

Aviso de update en runtime (spec ``self-update-notice.md``).

## `UpdateNotice`

Aviso de update para mostrar al usuario (inmutable).

### `notice\_default\_path(repo: Path \| None = None) -> Path`

Ruta por defecto del state (junto al journal, no se toca hasta fetch).

### `load\_notice\_state(state\_path: Path) -> dict[str, Any]`

Lee el state ({} si falta o esta corrupto; nunca lanza).

### `update\_notice(repo: Path, \*, state\_path: Path \| None = None, cooldown\_hours: float = DEFAULT\_COOLDOWN\_HOURS, run\_git: RunGit \| None = None) -> UpdateNotice \| None`

Aviso de update con rate-limit (spec SU-01..SU-05).

**Parámetros:**

- `repo`: Raiz del repositorio local.
- `state\_path`: Ruta del state (default ``<repo>/.swarmind/notice.json``).
- `cooldown\_hours`: Horas entre fetches (``0`` anula el rate-limit).
- `run\_git`: Runner DI para tests sin red.

**Retorna:** ``UpdateNotice`` si toca avisar; ``None`` si esta en cooldown, es

**Retorna:** degradado (SU-03) o falla algo (SU-05: nunca lanza).
