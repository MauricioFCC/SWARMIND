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

**Parámetros:**

- `a`: Panel (T, N) de valores (puede contener NaN).
- `b`: Panel (T, N) de valores (puede contener NaN).
- `window`: Tamano de la ventana rolling (<= 1 o > T -> todo NaN).

**Retorna:** Panel (T, N) con la correlacion en [-1, 1]; NaN donde < 2 pares

**Retorna:** completos o varianza ~ 0.

**Lanza:**

- `ValueError`: Si la shape de ``a`` y ``b`` no coinciden.

### `ts\_rank(x: Any, window: int) -> NDArray[np.float64]`

Rank del ultimo valor dentro de la ventana (midrank, por columna).

**Parámetros:**

- `x`: Panel ``(T, N)`` de valores (puede contener NaN).
- `window`: Tamano de la ventana rolling (``<= 1`` o ``> T`` -> todo NaN).

**Retorna:** Panel ``(T, N)`` con el midrank normalizado en ``[0, 1]`` (NaN donde no

**Retorna:** hay al menos 2 valores finitos en la ventana).
