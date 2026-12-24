<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.skill_lift_runner`

skill\_lift\_runner.py — Runner REAL y determinista para Paired Evaluation (Skill Lift).

### `skill\_marker(skill: str) -> str`

Token de frontmatter que identifica el contexto como perteneciente a la skill.

### `default\_skill\_loader(skill\_name: str) -> str`

Carga ``.opencode/skills/<name>/SKILL.md`` (best-effort, sin excepcion).

## `SkillLiftRunner`

Runner determinista: carga skill, resuelve output y corre el verifier de la tarea.
