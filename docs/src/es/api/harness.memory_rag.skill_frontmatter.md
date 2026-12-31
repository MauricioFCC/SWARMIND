<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.skill_frontmatter`

Validador de skills al estandar agentskills.io (progressive disclosure L1).

## `SkillFrontmatterValidator(\_SkillFrontmatterReportMixin)`

Valida archivos y directorios de skills contra agentskills.io L1.

### `validate\_file(skill\_md\_path: str \| Path) -> SkillReport`

Valida un archivo SKILL.md contra el estandar agentskills.io L1.

**Parámetros:**

- `skill\_md\_path`: Ruta al archivo SKILL.md.

**Retorna:** SkillReport con errors/warnings (nunca lanza excepciones).

### `validate\_directory(skill\_dir: str \| Path) -> SkillReport`

Valida el directorio de un skill (SKILL.md + estructura opcional).

**Parámetros:**

- `skill\_dir`: Directorio que contiene SKILL.md.

**Retorna:** SkillReport con warnings por directorios opcionales ausentes.

### `validate\_all(skills\_root: str \| Path) -> tuple[SkillReport, ...]`

Valida todos los skills bajo ``skills\_root/\*/SKILL.md``.

**Parámetros:**

- `skills\_root`: Directorio raiz que contiene los directorios de skills.

**Retorna:** Tupla de SkillReport ordenada por nombre de skill.
