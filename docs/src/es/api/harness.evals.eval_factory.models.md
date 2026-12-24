<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.eval_factory.models`

Modelos de datos del framework de evaluacion multi-capa.

## `EvalResult`

Resultado individual de una evaluacion sobre una capa del stack.

## `EvalSuite`

Suite de evaluaciones que se ejecutan como una unidad coherente.

### `run(concurrency: int = 1) -> EvalReport`

Ejecuta todas las evaluaciones de la suite y genera un reporte.

**Parámetros:**

- `concurrency`: Numero de evaluaciones paralelas (>1 usa un pool de
hilos; el orden de los resultados se preserva).

**Retorna:** EvalReport con el resumen completo de la ejecucion.

### `add\_eval(eval\_entry: EvalResult \| Callable[[], list[EvalResult]]) -> None`

Agrega una evaluacion a la suite en tiempo de construccion.

**Parámetros:**

- `eval\_entry`: EvalResult directo o funcion callable que retorna list[EvalResult].

**Lanza:**

- `TypeError`: Si eval\_entry no es del tipo esperado.

### `compare(other: EvalSuite) -> EvalDiff`

Compara los resultados de esta suite con otra, produciendo un diff.

**Parámetros:**

- `other`: Otra suite contra la cual comparar.

**Retorna:** EvalDiff con regresiones, mejoras y nuevos resultados.

**Lanza:**

- `TypeError`: Si other no es una instancia de EvalSuite.

## `EvalReport`

Reporte generado tras ejecutar una suite de evaluaciones.

### `from\_results(suite\_name: str, results: list[EvalResult], elapsed: float, latency\_per\_result: list[float] \| None = None) -> EvalReport`

Construye un EvalReport a partir de la lista de resultados y tiempo transcurrido.

**Parámetros:**

- `suite\_name`: Nombre de la suite evaluada.
- `results`: Resultados individuales de evaluacion.
- `elapsed`: Tiempo total de ejecucion en segundos.
- `latency\_per\_result`: Latencia individual por resultado (opcional).

**Retorna:** Instancia de EvalReport con metricas agregadas y recomendaciones.

## `EvalDiff`

Diferencias calculadas entre dos ejecuciones de evaluacion (before/after).
