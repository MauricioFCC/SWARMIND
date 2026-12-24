<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.skill_utility`

Skill Utility — asignacion de utilidad y retencion de skills (SESA).

## `SkillUtility`

Snapshot inmutable de la utilidad observada de un skill.

### `to\_dict() -> dict[str, Any]`

Serializa el snapshot a un dict plano para persistencia JSON.

**Retorna:** Dict con ``name``, ``helpful``, ``hurt`` y ``retrievals``.

### `from\_dict(data: dict[str, Any]) -> SkillUtility`

Deserializa un snapshot desde un dict (tolerante a campos faltantes).

**Parámetros:**

- `data`: Dict con al menos ``name``; el resto opcional (default 0).

**Retorna:** La instancia ``SkillUtility`` reconstruida.

## `SkillUtilityTracker`

Rastrea y persiste la utilidad observada de los skills (SESA retention).

### `mark\_helpful(name: str) -> None`

Marca el skill como usado en una trayectoria CORRECTA.

**Parámetros:**

- `name`: Nombre del skill invocado.

### `mark\_hurt(name: str) -> None`

Marca el skill como usado en una trayectoria INCORRECTA sustantiva.

**Parámetros:**

- `name`: Nombre del skill invocado.

### `mark\_retrieval(name: str) -> None`

Registra una recuperacion/invocacion del skill.

**Parámetros:**

- `name`: Nombre del skill recuperado.

### `get(name: str) -> SkillUtility`

Devuelve el snapshot de utilidad de un skill.

**Parámetros:**

- `name`: Nombre del skill consultado.

**Retorna:** El ``SkillUtility`` observado, o uno con contadores en cero si no existe.

### `names() -> list[str]`

Lista los nombres de las skills rastreadas actualmente.

**Retorna:** Lista con los nombres rastreados (en orden de insercion).

### `evictable(\*, min\_retrievals: int = MIN\_RETRIEVALS) -> list[SkillUtility]`

Lista los skills con utilidad neta negativa y suficiente uso.

**Parámetros:**

- `min\_retrievals`: Minimo de recuperaciones para ser evictable.

**Retorna:** Snapshots evictables ordenados por ``net`` ascendente (los mas

**Retorna:** daninos primero).

### `prune(\*, min\_retrievals: int = MIN\_RETRIEVALS) -> list[str]`

Ejecuta la eviction: elimina el ``.md`` y el registro del tracker.

**Parámetros:**

- `min\_retrievals`: Minimo de recuperaciones para ser evictable.

**Retorna:** Nombres de los skills eliminados, en el orden de ``evictable``.
