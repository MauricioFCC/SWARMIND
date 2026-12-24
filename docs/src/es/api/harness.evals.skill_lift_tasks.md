<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.skill_lift_tasks`

skill\_lift\_tasks.py — Catalogo determinista de tareas para Skill Lift (paired eval).

## `LiftTask`

Tarea de Skill Lift con verifier determinista.

### `verify\_atdd\_cycle(output: str) -> bool`

Verifica el ciclo Spec->Test->Code con evidencia RED/GREEN.

### `verify\_agent\_rigor\_evidence(output: str) -> bool`

Verifica la disciplina pre-merge: check ejecutable + evidencia cruda.

### `verify\_skill\_frontmatter(output: str) -> bool`

Verifica un SKILL.md con frontmatter valido y description pushy.

### `verify\_security\_finding(output: str) -> bool`

Verifica un hallazgo de seguridad accionable (estandar + amenaza + severidad).

### `verify\_architecture\_decision(output: str) -> bool`

Verifica un ADR con patron, trade-offs explicitos y veredicto.

### `verify\_evolve\_loop(output: str) -> bool`

Verifica el loop ASI-Evolve (Learn -> Design -> Experiment -> Analyze).

### `verify\_data\_science\_eval(output: str) -> bool`

Verifica un plan ML con split, metrica y baseline declarados antes de entrenar.

## `SkillLiftCatalog`

Catalogo inmutable de tareas de Skill Lift con busqueda por id/skill.

### `get(task\_id: str) -> LiftTask`

Devuelve la tarea por id.

### `tasks\_for\_skill(skill: str) -> list[LiftTask]`

Lista las tareas asociadas a una skill (preserva orden del catalogo).

### `all\_tasks() -> list[LiftTask]`

Devuelve todas las tareas en orden de definicion.

### `skills() -> list[str]`

Lista las skills presentes en el catalogo (unicas, preservando orden).

### `task\_ids() -> list[str]`

Lista los identificadores de todas las tareas.
