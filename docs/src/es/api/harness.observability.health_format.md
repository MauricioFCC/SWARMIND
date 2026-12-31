<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.observability.health_format`

Formateo de estados y metricas del panel de salud (SP-19).

### `status\_from\_bool(ok: bool \| None) -> GateStatus`

Traduce un booleano opcional de gate a ``pass``/``fail``/``unknown``.

**Parámetros:**

- `ok`: Resultado del gate, o ``None`` si no hay datos.

**Retorna:** ``"unknown"`` con ``None``; ``"pass"`` o ``"fail"`` en otro caso.

### `fmt\_rate(value: float \| None) -> str`

Formatea una tasa opcional con 2 decimales o ``unknown``.

**Parámetros:**

- `value`: Tasa en ``[0, 1]`` o ``None`` sin datos.

**Retorna:** Cadena formateada (``"unknown"`` si no hay datos).

### `fmt\_field(value: object \| None) -> str`

Formatea un campo escalar opcional o ``unknown`` si no hay datos.

**Parámetros:**

- `value`: Valor escalar o ``None``.

**Retorna:** Cadena del valor o ``"unknown"``.
