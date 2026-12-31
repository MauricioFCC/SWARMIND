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

**Parámetros:**

- `unit\_id`: Identificador estable (p. ej. id de sesión).
- `salt`: Sal para separar experimentos.

**Retorna:** Bucket en ``0..99`` derivado de SHA-256.

**Lanza:**

- `ValueError`: Si ``unit\_id`` está vacío.

### `assign(unit\_id: str, percent: int, salt: str = '') -> bool`

Decide si una unidad entra en la cohorte del ``percent``.

**Parámetros:**

- `unit\_id`: Identificador estable.
- `percent`: Porcentaje de exposición (0..100).
- `salt`: Sal del experimento.

**Retorna:** True si la unidad cae dentro del porcentaje.

**Lanza:**

- `ValueError`: Si ``percent`` está fuera de ``0..100``.

### `wilson\_bounds(failures: int, samples: int, z: float = DEFAULT\_Z) -> tuple[float, float]`

Cota de Wilson para la tasa de fallo.

**Parámetros:**

- `failures`: Fallos observados (0..samples).
- `samples`: Muestras observadas (>= 0).
- `z`: Cuantil normal (1.96 = 95 %).

**Retorna:** ``(lower, upper)`` acotadas a ``[0, 1]``; ``(0, 1)`` sin muestra.

**Lanza:**

- `ValueError`: Si ``failures`` o ``samples`` son inválidos.

### `evaluate\_stage(samples: int, failures: int, max\_fail\_rate: float, min\_samples: int = DEFAULT\_MIN\_SAMPLES, critical\_failures: int = 0, z: float = DEFAULT\_Z) -> StageEvaluation`

Evalúa una etapa del canary.

**Parámetros:**

- `samples`: Sesiones observadas.
- `failures`: Fallos observados.
- `max\_fail\_rate`: Tasa de fallo máxima aceptable (0..1).
- `min\_samples`: Muestras mínimas antes de decidir.
- `critical\_failures`: Fallos que fuerzan rollback (p. ej. pérdida de datos).
- `z`: Cuantil normal para la cota.

**Retorna:** Evaluación con veredicto.

**Lanza:**

- `ValueError`: Si la tasa o los conteos son inválidos.

### `evaluate\_plan(stages: Sequence[int], outcomes: Mapping[int, tuple[int, int]], max\_fail\_rate: float, min\_samples: int = DEFAULT\_MIN\_SAMPLES, criticals: Mapping[int, int] \| None = None, z: float = DEFAULT\_Z) -> CanaryReport`

Evalúa un plan de etapas hasta la primera que no promueve.

**Parámetros:**

- `stages`: Porcentajes en orden (p. ej. ``(5, 20, 50, 100)``).
- `outcomes`: ``percent -> (samples, failures)``.
- `max\_fail\_rate`: Tasa de fallo máxima aceptable.
- `min\_samples`: Muestras mínimas por etapa.
- `criticals`: ``percent -> fallos críticos`` (opcional).
- `z`: Cuantil normal.

**Retorna:** ``CanaryReport`` con la decisión y el siguiente porcentaje.
