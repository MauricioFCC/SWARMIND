<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.skill_lift_runner`

skill\_lift\_runner.py — Runner REAL y determinista para Paired Evaluation (Skill Lift).

### `skill\_marker(skill: str) -> str`

Token de frontmatter que identifica el contexto como perteneciente a la skill.

**Parámetros:**

- `skill`: Nombre de la skill.

**Retorna:** La linea de frontmatter ``name: <skill>``.

### `default\_skill\_loader(skill\_name: str) -> str`

Carga ``.opencode/skills/<name>/SKILL.md`` (best-effort, sin excepcion).

**Parámetros:**

- `skill\_name`: Nombre de la skill (== nombre de directorio).

**Retorna:** Contenido UTF-8 del ``SKILL.md``; cadena vacia si no existe o no se lee.

## `SkillLiftRunner`

Runner determinista: carga skill, resuelve output y corre el verifier de la tarea.
