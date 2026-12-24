<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.observability.harness_health`

Harness Health — panel unificado de salud del harness (3 medidores + lift).

## `HealthThresholds`

Umbrales inmutables que gobiernan los gates del panel de salud.

### `from\_env() -> HealthThresholds`

Construye los umbrales desde el entorno (defaults seguros).

**Retorna:** ``HealthThresholds`` con los overrides presentes (o defaults).

**Lanza:**

- `ValueError`: Si los valores del entorno violan la validacion.

## `HarnessHealth`

Snapshot inmutable de la salud agregada del harness.

## `HarnessHealthReporter`

Agrega los medidores del harness en un panel de salud con gates.

### `collect() -> HarnessHealth`

Reune las metricas de cada medidor y calcula el veredicto (None-safe).

### `verdict() -> HealthVerdict`

Calcula y devuelve el veredicto agregado actual.

**Retorna:** ``"healthy"``, ``"degraded"``, ``"unhealthy"`` o ``"unknown"``.

### `report() -> dict`

Genera el reporte serializable del panel (salud + umbrales + fallos).

**Retorna:** Dict con los campos de ``HarnessHealth``, los ``thresholds``

**Retorna:** aplicados y la lista de ``failures`` (nombres de gates fallidos).

### `to\_json(path: Path) -> bool`

Persiste el reporte a JSON (best-effort, no falla el flujo).

**Parámetros:**

- `path`: Ruta destino (se crean los directorios padre si faltan).

**Retorna:** ``True`` si se escribio correctamente; ``False`` ante ``OSError``

**Retorna:** (se emite un warning, sin except silencioso).

### `summary\_markdown() -> str`

Renderiza el panel legible en Markdown (para PR/CI step summary).

**Retorna:** Cadena Markdown con el veredicto y una tabla de metricas/gates.
