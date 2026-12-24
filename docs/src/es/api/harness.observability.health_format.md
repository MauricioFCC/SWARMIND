<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.observability.health_format`

Formateo de estados y metricas del panel de salud (SP-19).

### `status\_from\_bool(ok: bool \| None) -> GateStatus`

Traduce un booleano opcional de gate a ``pass``/``fail``/``unknown``.

### `fmt\_rate(value: float \| None) -> str`

Formatea una tasa opcional con 2 decimales o ``unknown``.

### `fmt\_field(value: object \| None) -> str`

Formatea un campo escalar opcional o ``unknown`` si no hay datos.
