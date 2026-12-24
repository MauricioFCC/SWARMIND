<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.skill_utility`

Skill Utility — asignacion de utilidad y retencion de skills (SESA).

## `SkillUtility`

Snapshot inmutable de la utilidad observada de un skill.

### `to\_dict() -> dict[str, Any]`

Serializa el snapshot a un dict plano para persistencia JSON.

### `from\_dict(data: dict[str, Any]) -> SkillUtility`

Deserializa un snapshot desde un dict (tolerante a campos faltantes).

## `SkillUtilityTracker`

Rastrea y persiste la utilidad observada de los skills (SESA retention).

### `mark\_helpful(name: str) -> None`

Marca el skill como usado en una trayectoria CORRECTA.

### `mark\_hurt(name: str) -> None`

Marca el skill como usado en una trayectoria INCORRECTA sustantiva.

### `mark\_retrieval(name: str) -> None`

Registra una recuperacion/invocacion del skill.

### `get(name: str) -> SkillUtility`

Devuelve el snapshot de utilidad de un skill.

### `names() -> list[str]`

Lista los nombres de las skills rastreadas actualmente.

### `evictable(\*, min\_retrievals: int = MIN\_RETRIEVALS) -> list[SkillUtility]`

Lista los skills con utilidad neta negativa y suficiente uso.

### `prune(\*, min\_retrievals: int = MIN\_RETRIEVALS) -> list[str]`

Ejecuta la eviction: elimina el ``.md`` y el registro del tracker.
