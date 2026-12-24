<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.regression_tracker`

Graduacion de evals capability -> regression (spec frontera 11.15).

## `RegressionReport`

Veredicto de una corrida contra la baseline historica de su suite.

## `RegressionTracker`

Historial append-only de suites de eval con veredicto de regression.

### `evaluate\_and\_record(suite: str, scores: Mapping[str, float], min\_pass\_rate: float = MIN\_REGRESSION\_PASS\_RATE, max\_drop\_pp: float = MAX\_DROP\_PP) -> RegressionReport`

Verdicta la corrida actual contra la baseline y la persiste.
