<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.canary`

canary.py — Canary de prompts/skills con decisión estadística.

## `Verdict(str, Enum)`

Resultado de evaluar una etapa del canary.

## `StageEvaluation`

Evaluación de una etapa.

## `CanaryReport`

Resultado de evaluar un plan completo.

### `bucket(unit\_id: str, salt: str = '') -> int`

Asigna una unidad (sesión) a un bucket 0..99 de forma determinista.

### `assign(unit\_id: str, percent: int, salt: str = '') -> bool`

Decide si una unidad entra en la cohorte del ``percent``.

### `wilson\_bounds(failures: int, samples: int, z: float = DEFAULT\_Z) -> tuple[float, float]`

Cota de Wilson para la tasa de fallo.

### `evaluate\_stage(samples: int, failures: int, max\_fail\_rate: float, min\_samples: int = DEFAULT\_MIN\_SAMPLES, critical\_failures: int = 0, z: float = DEFAULT\_Z) -> StageEvaluation`

Evalúa una etapa del canary.

### `evaluate\_plan(stages: Sequence[int], outcomes: Mapping[int, tuple[int, int]], max\_fail\_rate: float, min\_samples: int = DEFAULT\_MIN\_SAMPLES, criticals: Mapping[int, int] \| None = None, z: float = DEFAULT\_Z) -> CanaryReport`

Evalúa un plan de etapas hasta la primera que no promueve.
