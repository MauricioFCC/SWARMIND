<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.alpha_mining.rolling_rank`

Rank rolling con Fenwick (O(T log m) por columna).

## `Fenwick`

Arbol de Fenwick (BIT) para conteos con updates O(log n).

### `add(index: int, delta: int) -> None`

Suma ``delta`` a la posicion ``index`` (1-based).

### `prefix(index: int) -> int`

Suma acumulada de ``1..index`` (0 si ``index`` <= 0).

### `ts\_corr(a: Any, b: Any, window: int) -> NDArray[np.float64]`

Correlacion Pearson rolling O(n) por pares completos (prefix sums).

### `ts\_rank(x: Any, window: int) -> NDArray[np.float64]`

Rank del ultimo valor dentro de la ventana (midrank, por columna).
