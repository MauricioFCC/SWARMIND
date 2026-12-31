<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.alpha_mining.factor_dsl_eval`

Evaluador numpy total del DSL de factores de alpha.

### `evaluate(expr: Expr, panel: Mapping[Field, NDArray[np.float64]]) -> NDArray[np.float64]`

Evalua el AST sobre un panel (T, N): \*\*total\*\*, nunca excepciones runtime.

**Parámetros:**

- `expr`: AST validado del factor.
- `panel`: Mapping Field -> ndarray (T, N).

**Retorna:** ndarray float64 (T, N) con los valores del factor.

**Lanza:**

- `ValueError`: Si falta una columna hoja del panel (WHAT+WHY+WHERE).
