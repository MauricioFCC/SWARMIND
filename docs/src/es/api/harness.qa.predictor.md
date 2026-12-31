<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.qa.predictor`

L1 — FailurePredictor: Prediccion de fallos basada en datos historicos.

## `HistorialEjecucion`

Registro inmutable de una ejecucion historica de test.

## `RiskScore`

Puntaje de riesgo calculado por el FailurePredictor.

## `FailurePredictor`

Predice fallos de tests usando analisis multi-factor.

### `registrar\_historial(registro: HistorialEjecucion) -> None`

Registra un historial de ejecucion para un test.

**Parámetros:**

- `registro`: HistorialEjecucion con datos de ejecuciones previas.

**Lanza:**

- `TypeError`: Si registro no es instancia de HistorialEjecucion.

### `predict(target: str, complexity: float = 0.0, churn: float = 0.0, coverage: float = 1.0) -> RiskScore`

Calcula el riesgo de fallo para un target dado.

**Parámetros:**

- `target`: Identificador del elemento a evaluar.
- `complexity`: Complejidad ciclomatica normalizada [0, 1].
- `churn`: Ratio de cambios recientes [0, 1].
- `coverage`: Cobertura de codigo [0, 1] (1 = 100%).

**Retorna:** RiskScore con la probabilidad estimada de fallo.

**Lanza:**

- `ValueError`: Si algun parametro numerico esta fuera de [0, 1].

### `predecir\_lote(targets: list[tuple[str, float, float, float]]) -> list[RiskScore]`

Ejecuta prediccion en lote para multiples targets.

**Parámetros:**

- `targets`: Lista de tuplas (target, complexity, churn, coverage).

**Retorna:** Lista de RiskScore en el mismo orden de entrada.

**Lanza:**

- `ValueError`: Si la lista de targets esta vacia.
