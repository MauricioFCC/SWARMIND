<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.skill_lift_tasks`

skill\_lift\_tasks.py — Catalogo determinista de tareas para Skill Lift (paired eval).

## `LiftTask`

Tarea de Skill Lift con verifier determinista.

### `verify\_atdd\_cycle(output: str) -> bool`

Verifica el ciclo Spec->Test->Code con evidencia RED/GREEN.

**Parámetros:**

- `output`: Salida a verificar.

**Retorna:** True si menciona las 4 fases (spec, test, code, refactor) y RED/GREEN.

### `verify\_agent\_rigor\_evidence(output: str) -> bool`

Verifica la disciplina pre-merge: check ejecutable + evidencia cruda.

**Parámetros:**

- `output`: Salida a verificar.

**Retorna:** True si cita un check (pytest y ruff) y su evidencia (passed/exit code).

### `verify\_skill\_frontmatter(output: str) -> bool`

Verifica un SKILL.md con frontmatter valido y description pushy.

**Parámetros:**

- `output`: Salida a verificar.

**Retorna:** True si abre con ``---``, declara ``name:`` y ``description:`` y la

**Retorna:** descripcion dispara con "Usar cuando".

### `verify\_security\_finding(output: str) -> bool`

Verifica un hallazgo de seguridad accionable (estandar + amenaza + severidad).

**Parámetros:**

- `output`: Salida a verificar.

**Retorna:** True si cita OWASP y STRIDE y ademas una referencia CWE o severidad.

### `verify\_architecture\_decision(output: str) -> bool`

Verifica un ADR con patron, trade-offs explicitos y veredicto.

**Parámetros:**

- `output`: Salida a verificar.

**Retorna:** True si cita un ADR, un patron (hexagonal) y sus trade-offs.

### `verify\_evolve\_loop(output: str) -> bool`

Verifica el loop ASI-Evolve (Learn -> Design -> Experiment -> Analyze).

**Parámetros:**

- `output`: Salida a verificar.

**Retorna:** True si nombra las 4 fases del loop de auto-mejora.

### `verify\_data\_science\_eval(output: str) -> bool`

Verifica un plan ML con split, metrica y baseline declarados antes de entrenar.

**Parámetros:**

- `output`: Salida a verificar.

**Retorna:** True si declara split, metrica y baseline (anti-leakage / anti-hedging).

## `SkillLiftCatalog`

Catalogo inmutable de tareas de Skill Lift con busqueda por id/skill.

### `get(task\_id: str) -> LiftTask`

Devuelve la tarea por id.

**Parámetros:**

- `task\_id`: Identificador de la tarea.

**Retorna:** class:`LiftTask` solicitada.

**Lanza:**

- `KeyError`: Si ``task\_id`` no existe en el catalogo.

### `tasks\_for\_skill(skill: str) -> list[LiftTask]`

Lista las tareas asociadas a una skill (preserva orden del catalogo).

**Parámetros:**

- `skill`: Nombre de la skill.

**Retorna:** Lista (posiblemente vacia) de tareas de esa skill.

### `all\_tasks() -> list[LiftTask]`

Devuelve todas las tareas en orden de definicion.

**Retorna:** Copia de la lista de tareas del catalogo.

### `skills() -> list[str]`

Lista las skills presentes en el catalogo (unicas, preservando orden).

**Retorna:** Nombres de skill sin duplicados en orden de primera aparicion.

### `task\_ids() -> list[str]`

Lista los identificadores de todas las tareas.

**Retorna:** Lista de ids en orden de definicion.
