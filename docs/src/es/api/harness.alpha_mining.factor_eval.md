<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.alpha_mining.factor_eval`

Evaluador de factores (spec frontera 11.16 — Hubble + NVIDIA + AlphaAgent).

## `FactorMetrics`

Metricas crudas de un factor contra retornos forward.

## `EvalVerdict`

Veredicto del eval agent sobre un factor.

### `forward\_returns(panel: dict[Field, NDArray[np.float64]], horizon: int = 1) -> NDArray[np.float64]`

Retornos forward desde CLOSE (NVIDIA forward\_periods).

**Parámetros:**

- `panel`: Panel OHLCV con Field.CLOSE (T, N).
- `horizon`: Dias hacia adelante.

**Retorna:** ``close[t+h]/close[t] - 1`` con las ultimas h filas

**Retorna:** en NaN (no tienen futuro observado).

### `evaluate\_values(values: NDArray[np.float64], forward: NDArray[np.float64]) -> FactorMetrics`

Computa IC/RankIC/t/p/nan\_rate de valores ya calculados.

**Parámetros:**

- `values`: Valores del factor (T, N).
- `forward`: Retornos forward (T, N) alineados.

**Retorna:** Metricas del factor (todas finitas; 0.0 si no hay filas validas).

**Lanza:**

- `ValueError`: Si las formas no coinciden.

### `decide(metrics: FactorMetrics, \*, min\_abs\_ic: float = DEFAULT\_MIN\_ABS\_IC, p\_value\_max: float = DEFAULT\_P\_VALUE\_MAX, min\_obs: int = DEFAULT\_MIN\_OBS, nan\_rate\_max: float = NAN\_RATE\_MAX) -> EvalVerdict`

Aplica los umbrales del eval agent y produce veredicto + sugerencias.

**Parámetros:**

- `metrics`: Metricas crutas.
- `min\_abs\_ic`: Umbral de \|RankIC\|.
- `p\_value\_max`: Umbral de significancia.
- `min\_obs`: Observaciones minimas.
- `nan\_rate\_max`: Fraccion maxima de NaN.

**Retorna:** Veredicto inmutable con razones legibles (vacio si acepta).

### `evaluate\_factor(expr: Expr, panel: dict[Field, NDArray[np.float64]], \*, horizon: int = 1, min\_abs\_ic: float = DEFAULT\_MIN\_ABS\_IC, p\_value\_max: float = DEFAULT\_P\_VALUE\_MAX, min\_obs: int = DEFAULT\_MIN\_OBS, nan\_rate\_max: float = NAN\_RATE\_MAX) -> EvalVerdict`

Pipeline completo: DSL -> valores -> metricas -> decision.

**Parámetros:**

- `expr`: AST del factor.
- `panel`: Panel OHLCV.
- `horizon`: Horizonte forward.
- `min\_abs\_ic`: Umbral de \|RankIC\|.
- `p\_value\_max`: Umbral de significancia.
- `min\_obs`: Observaciones minimas.
- `nan\_rate\_max`: Fraccion maxima de NaN.

**Retorna:** Veredicto del eval agent.
