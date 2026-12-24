<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.skill_lift`

Skill Lift — evaluacion pareada (paired evaluation) skill-on vs skill-off.

## `LiftResult`

Resultado de la evaluacion pareada de una skill.

## `SkillLiftEvaluator`

Evaluador pareado determinista skill-on vs skill-off.

### `evaluate(skill: str, tasks: list[str], \*, trials: int = DEFAULT\_TRIALS) -> LiftResult`

Mide el lift de una skill sobre un conjunto de tareas (on/off).

### `evaluate\_all(skills: list[str], tasks: list[str], \*, trials: int = DEFAULT\_TRIALS) -> list[LiftResult]`

Evalua varias skills y las ordena por lift descendente.

### `report(results: Iterable[LiftResult]) -> dict[str, float]`

Agrega los resultados en un resumen por veredicto.
