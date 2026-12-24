<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.continuous_verifier`

Continuous Verification (CV) post-deploy — ADR-0033, plan maestro Fase 3.3.

## `MetricSample`

Muestra de una metrica de negocio post-despliegue.

### `to\_dict() -> dict[str, float \| str]`

Serializa la muestra a dict plano.

**Retorna:** dict con las claves "metric", "value" y "timestamp".

## `VerificationResult`

Resultado de una verificacion continua de despliegue.

### `to\_dict() -> dict`

Serializa el resultado a dict plano (copias defensivas).

**Retorna:** dict con deployment\_id, passed, degraded\_metrics,

**Retorna:** rollback\_triggered y details.

## `ContinuousVerifier`

Verificador continuo de metricas post-despliegue.

### `register\_baseline(deployment\_id: str, baseline: dict[str, float]) -> None`

Registra el baseline pre-deploy de un despliegue.

**Parámetros:**

- `deployment\_id`: identificador unico del despliegue.
- `baseline`: dict metrica -> valor pre-despliegue.

**Lanza:**

- `ValueError`: si deployment\_id esta vacio o baseline es vacio.

### `record\_sample(deployment\_id: str, metric: str, value: float) -> None`

Registra una muestra post-deploy con el timestamp del clock.

**Parámetros:**

- `deployment\_id`: identificador del despliegue.
- `metric`: nombre de la metrica muestreada.
- `value`: valor observado de la metrica.

### `verify(deployment\_id: str, current: dict[str, float] \| None = None) -> VerificationResult`

Compara cada metrica del baseline con el valor actual.

**Parámetros:**

- `deployment\_id`: identificador del despliegue verificado.
- `current`: dict metrica -> valor actual (opcional; alternativo
a las muestras registradas).

**Retorna:** VerificationResult con passed, metricas degradadas,

**Retorna:** rollback\_triggered y detalles por metrica.

**Lanza:**

- `ValueError`: si no hay baseline registrado para el despliegue.

### `check\_window(deployment\_id: str) -> tuple[bool, dict]`

Verifica si la ventana de monitoreo sigue activa.

**Parámetros:**

- `deployment\_id`: identificador del despliegue.

**Retorna:** Tupla (activa, muestras\_por\_metrica) donde activa es True si el

**Retorna:** tiempo transcurrido es menor a la ventana, y muestras\_por\_metrica

**Retorna:** mapea cada metrica a la lista de valores muestreados.

### `rollback(deployment\_id: str, reason: str) -> str`

Ejecuta el rollback del despliegue y lo registra en el log interno.

**Parámetros:**

- `deployment\_id`: identificador del despliegue a revertir.
- `reason`: motivo del rollback.

**Retorna:** Mensaje "ROLLBACK: <deployment\_id> — <reason>".

### `get\_rollback\_log() -> list[dict]`

Historial de rollbacks ejecutados.

**Retorna:** Lista de entradas con deployment\_id, reason, timestamp y message.

### `stats() -> dict`

Resumen de actividad del verificador.

**Retorna:** dict con "verified\_deployments" (despliegues unicos verificados),

**Retorna:** "rollbacks" (rollbacks registrados) y "degraded\_metrics"

**Retorna:** (total de metricas degradadas detectadas).
