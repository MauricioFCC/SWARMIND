<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.observability.token_telemetry`

TokenTelemetry — telemetria de tokens y cache por rol (FR-A1, ADR-0103).

## `UsageRecord`

Registro inmutable de un uso de tokens (IMM: frozen dataclass).

## `TokenTelemetry`

Acumulador thread-safe de telemetria de tokens por rol.

### `record\_usage(role: str, cached: int, input: int, output: int) -> None`

Registra un uso de tokens para un rol (thread-safe).

**Parámetros:**

- `role`: Rol/agente (no vacio).
- `cached`: Tokens servidos desde cache (>= 0).
- `input`: Tokens de entrada no cacheados (>= 0).
- `output`: Tokens de salida (>= 0).

**Lanza:**

- `ValueError`: Si ``role`` esta vacio o algun conteo es negativo
(WHAT+WHY+WHERE).

### `hit\_rate() -> float`

Calcula el acierto de cache global.

**Retorna:** ``total\_cached / (total\_input + total\_cached)`` o ``0.0`` si el

**Retorna:** denominador es cero.

### `gate\_ok(threshold: float = 0.8) -> bool`

Evalua si el ``hit\_rate`` alcanza el umbral (compuerta TKN).

**Parámetros:**

- `threshold`: Umbral minimo de acierto de cache (default 0.80).

**Retorna:** True si ``hit\_rate() >= threshold``.

### `report() -> dict`

Genera el resumen agregado por rol, total y ``hit\_rate``.

**Retorna:** Dict con ``roles`` (desglose por rol), ``total`` (agregado) y

**Retorna:** ``hit\_rate`` global.

### `to\_json(path: Path) -> bool`

Persiste los registros a JSON (best-effort, no falla el flujo).

**Parámetros:**

- `path`: Ruta destino (no se crean directorios padre).

**Retorna:** True si se escribio correctamente; False ante ``OSError``

**Retorna:** (se emite un warning, sin except silencioso).

### `from\_json(path: Path) -> TokenTelemetry \| None`

Carga registros desde JSON (best-effort).

**Parámetros:**

- `path`: Ruta del archivo a leer.

**Retorna:** Instancia con los registros reconstruidos, o None ante

**Retorna:** ``OSError``/JSON invalido (se emite warning).

## `TelemetryGate`

Compuerta de cache-hit sobre una ``TokenTelemetry`` (FR-3, TKN).

### `check(telemetry: TokenTelemetry) -> tuple[bool, str]`

Evalua el ``hit\_rate`` de ``telemetry`` contra el umbral.

**Parámetros:**

- `telemetry`: Acumulador de telemetria a inspeccionar.

**Retorna:** Tupla ``(ok, message)``. ``ok`` es ``True`` si

**Retorna:** ``hit\_rate >= threshold``; en caso contrario ``ok`` es ``False`` y

**Retorna:** ``message`` describe el "cache-buster" con la sugerencia de

**Retorna:** re-shapear el prompt (estables primero).
