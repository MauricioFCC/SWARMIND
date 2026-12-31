<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.observability.usage_meter`

usage\_meter.py — medición real de tokens y routing basado en consumo (SP-08).

## `UsageEvent`

Consumo observado de una llamada al modelo.

## `ModelUsage`

Estadísticas agregadas de un modelo.

## `UsageMeter`

Registro de consumo real y router basado en mediciones.

### `record(event: UsageEvent) -> None`

Registra un evento de consumo.

**Parámetros:**

- `event`: Consumo observado.

### `totals() -> ModelUsage`

Agregado de todos los eventos.

**Retorna:** ``ModelUsage`` global.

### `per\_model() -> dict[str, ModelUsage]`

Agregado por clave ``provider/model``.

**Retorna:** Dict ordenado clave -> ``ModelUsage``.

### `calibration\_ratio() -> float`

Relación tokens reales / estimados.

**Retorna:** Ratio redondeado; 0.0 si no hay estimaciones.

### `route(candidates: Sequence[str], \*, budget\_tokens: int) -> str \| None`

Elige modelo por consumo medido y presupuesto.

**Parámetros:**

- `candidates`: Claves ``provider/model``.
- `budget\_tokens`: Presupuesto de tokens por llamada (>=0).

**Retorna:** Clave elegida o ``None``.

### `report() -> dict[str, object]`

Resumen serializable del medidor.

**Retorna:** Dict con totales, modelos y ratio de calibración.
