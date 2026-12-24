<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.observability.token_telemetry`

TokenTelemetry — telemetria de tokens y cache por rol (FR-A1, ADR-0103).

## `UsageRecord`

Registro inmutable de un uso de tokens (IMM: frozen dataclass).

## `TokenTelemetry`

Acumulador thread-safe de telemetria de tokens por rol.

### `record\_usage(role: str, cached: int, input: int, output: int) -> None`

Registra un uso de tokens para un rol (thread-safe).

### `hit\_rate() -> float`

Calcula el acierto de cache global.

### `gate\_ok(threshold: float = 0.8) -> bool`

Evalua si el ``hit\_rate`` alcanza el umbral (compuerta TKN).

### `report() -> dict`

Genera el resumen agregado por rol, total y ``hit\_rate``.

### `to\_json(path: Path) -> bool`

Persiste los registros a JSON (best-effort, no falla el flujo).

### `from\_json(path: Path) -> TokenTelemetry \| None`

Carga registros desde JSON (best-effort).

## `TelemetryGate`

Compuerta de cache-hit sobre una ``TokenTelemetry`` (FR-3, TKN).

### `check(telemetry: TokenTelemetry) -> tuple[bool, str]`

Evalua el ``hit\_rate`` de ``telemetry`` contra el umbral.
