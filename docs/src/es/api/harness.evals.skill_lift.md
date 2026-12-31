<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.skill_lift`

Skill Lift — evaluacion pareada (paired evaluation) skill-on vs skill-off.

## `LiftResult`

Resultado de la evaluacion pareada de una skill.

## `SkillLiftEvaluator`

Evaluador pareado determinista skill-on vs skill-off.

### `evaluate(skill: str, tasks: list[str], \*, trials: int = DEFAULT\_TRIALS) -> LiftResult`

Mide el lift de una skill sobre un conjunto de tareas (on/off).

**Parámetros:**

- `skill`: Nombre de la skill a evaluar (no vacio).
- `tasks`: Lista de identificadores de tarea (no vacia).
- `trials`: Corridas por tarea y condicion (>= 1).

**Retorna:** LiftResult con tasas, delta, veredicto y notas.

**Lanza:**

- `ValueError`: Si ``skill`` o ``tasks`` estan vacios, o ``trials`` < 1.

### `evaluate\_all(skills: list[str], tasks: list[str], \*, trials: int = DEFAULT\_TRIALS) -> list[LiftResult]`

Evalua varias skills y las ordena por lift descendente.

**Parámetros:**

- `skills`: Nombres de skills a evaluar (no vacia).
- `tasks`: Tareas sobre las que evaluar cada skill (no vacia).
- `trials`: Corridas por tarea y condicion (>= 1).

**Retorna:** Lista de LiftResult ordenada por ``delta\_pp`` de mayor a menor.

**Lanza:**

- `ValueError`: Si ``skills`` esta vacia.

### `report(results: Iterable[LiftResult]) -> dict[str, float]`

Agrega los resultados en un resumen por veredicto.

**Parámetros:**

- `results`: Resultados de lift a resumir.

**Retorna:** Diccionario con conteos ``useful``, ``neutral``, ``harmful`` y la

**Retorna:** ``mean\_delta\_pp`` (media de delta, 0.0 si no hay resultados).
