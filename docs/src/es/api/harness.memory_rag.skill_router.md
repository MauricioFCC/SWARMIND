<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.skill_router`

skill\_router.py â€” Router semantico de skills via LanceDB.

### `load\_skill\_registry(registry\_path: str \| Path \| None = None) -> list[dict[str, Any]]`

Carga (con cache) el registry de skills desde el SSOT YAML.

**Parámetros:**

- `registry\_path`: Ruta alternativa al registry; por defecto el SSOT del
repo (``.opencode/skills/skills\_registry.yaml``).

**Retorna:** Lista de entradas ``{name, domain, keywords}`` (misma instancia cacheada

**Retorna:** por ruta).

## `SkillRouter`

Router semantico de skills.

### `route(message: str, max\_skills: int = MAX\_SKILLS\_PER\_TASK) -> list[str]`

Encuentra los skills mas relevantes para un mensaje.

**Parámetros:**

- `message`: Mensaje del usuario.
- `max\_skills`: Maximo de skills a retornar (default: 2).

**Retorna:** Lista de nombres de skills a activar (siempre incluye ALWAYS\_ACTIVE).

### `build\_context(skill\_names: list[str]) -> str`

Construye contexto SOLO para los skills seleccionados.

**Parámetros:**

- `skill\_names`: Lista de skills a incluir.

**Retorna:** String de contexto (mucho mas corto que cargar todos los skills).

### `estimate\_tokens(skill\_names: list[str]) -> int`

Estima tokens que consumiran los skills seleccionados.

### `get\_available\_skills() -> list[str]`

Retorna lista de todos los skills disponibles.
