<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.continuous_verifier`

Continuous Verification (CV) post-deploy — ADR-0033, plan maestro Fase 3.3.

## `MetricSample`

Muestra de una metrica de negocio post-despliegue.

### `to\_dict() -> dict[str, float \| str]`

Serializa la muestra a dict plano.

## `VerificationResult`

Resultado de una verificacion continua de despliegue.

### `to\_dict() -> dict`

Serializa el resultado a dict plano (copias defensivas).

## `ContinuousVerifier`

Verificador continuo de metricas post-despliegue.

### `register\_baseline(deployment\_id: str, baseline: dict[str, float]) -> None`

Registra el baseline pre-deploy de un despliegue.

### `record\_sample(deployment\_id: str, metric: str, value: float) -> None`

Registra una muestra post-deploy con el timestamp del clock.

### `verify(deployment\_id: str, current: dict[str, float] \| None = None) -> VerificationResult`

Compara cada metrica del baseline con el valor actual.

### `check\_window(deployment\_id: str) -> tuple[bool, dict]`

Verifica si la ventana de monitoreo sigue activa.

### `rollback(deployment\_id: str, reason: str) -> str`

Ejecuta el rollback del despliegue y lo registra en el log interno.

### `get\_rollback\_log() -> list[dict]`

Historial de rollbacks ejecutados.

### `stats() -> dict`

Resumen de actividad del verificador.
