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

### `predict(target: str, complexity: float = 0.0, churn: float = 0.0, coverage: float = 1.0) -> RiskScore`

Calcula el riesgo de fallo para un target dado.

### `predecir\_lote(targets: list[tuple[str, float, float, float]]) -> list[RiskScore]`

Ejecuta prediccion en lote para multiples targets.
