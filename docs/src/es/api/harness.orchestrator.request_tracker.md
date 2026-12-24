<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.request_tracker`

Correlación petición/respuesta sobre el kernel (AC-KN5).

## `BusPort(Protocol)`

Puerto mínimo de bus que consume el tracker.

### `subscribe(kind: str, handler: Callable[..., Any]) -> None`

Registra el handler de un tipo de mensaje.

### `publish(kind: str, payload: Mapping[str, Any] \| None = None, \*, trace\_id: str = '', source: str = '', drain: bool = True) -> Any`

Publica un mensaje y (opcionalmente) lo despacha.

## `RequestTimeoutError(TimeoutError)`

No hubo respuesta correlacionada dentro del presupuesto de tiempo.

## `RequestTracker`

Correlaciona peticiones y respuestas por ``trace\_id``.

### `request(kind: str, payload: Mapping[str, Any] \| None = None, \*, reply\_kind: str, timeout\_s: float, trace\_id: str \| None = None, source: str = 'request\_tracker') -> dict[str, Any]`

Envía una petición y devuelve la respuesta correlacionada.

**Parámetros:**

- `kind`: Tipo del mensaje de petición.
- `payload`: Datos de la petición.
- `reply\_kind`: Tipo del mensaje de respuesta esperado.
- `timeout\_s`: Presupuesto máximo en segundos (debe ser > 0).
- `trace\_id`: Correlación explícita (por defecto se genera).
- `source`: Origen lógico de la petición.

**Retorna:** Payload de la respuesta correlacionada.

**Lanza:**

- `ValueError`: Si ``timeout\_s`` no es positivo.
- `RequestTimeoutError`: Si no hay respuesta o se excede el presupuesto.
