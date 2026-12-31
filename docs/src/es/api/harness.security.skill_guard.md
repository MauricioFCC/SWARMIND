<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.skill_guard`

Guard de skills anti prompt-injection (ciclo 11.18 — arXiv 2608.29596).

## `SkillFinding`

Hallazgo inmutable de una auditoria de skills (orden determinista).

### `parse\_frontmatter(text: str) -> dict[str, object]`

Parsea el frontmatter YAML delimited por ``---``.

**Lanza:**

- `ValueError`: Sin delimitador, sin cierre, YAML corrupto o que no
resuelve a mapping (errors accionables WHAT/WHY/WHERE).

### `scan\_skill\_text(skill: str, text: str) -> tuple[SkillFinding, ...]`

Audita el texto de un skill: frontmatter + prosa hostil.

**Parámetros:**

- `skill`: Nombre del skill (para el finding).
- `text`: Contenido completo (frontmatter + cuerpo).

**Retorna:** Tupla de ``SkillFinding`` ordenada por (skill, categoria, detalle).

**Retorna:** Frontmatter invalido corta el scan con un finding de alta severidad.

### `scan\_skills\_root(root: Path) -> tuple[SkillFinding, ...]`

Audita todos los skills descubiertos como ``<root>/<skill>/SKILL.md``.

**Lanza:**

- `ValueError`: Si algum SKILL.md no es UTF-8 valido.
