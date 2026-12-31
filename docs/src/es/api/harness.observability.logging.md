<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.observability.logging`

Structured logging utility for Swarmind with JSON format, correlation IDs,

### `setup\_structured\_logging(level: int = logging.INFO) -> None`

Configure structured JSON logging for the application.

**Parámetros:**

- `level`: Logging level (default: INFO)

### `set\_trace\_context(correlation\_id: str \| None = None, trace\_id: str \| None = None, span\_id: str \| None = None) -> None`

Set trace context variables for the current execution context.

**Parámetros:**

- `correlation\_id`: Correlation ID for grouping related operations
- `trace\_id`: Trace ID for distributed tracing
- `span\_id`: Span ID for the current operation

### `generate\_correlation\_id() -> str`

Generate a new correlation ID.

### `generate\_trace\_id() -> str`

Generate a new trace ID.

### `generate\_span\_id() -> str`

Generate a new span ID.

### `with\_observability(operation\_name: str \| None = None)`

Decorator that adds observability (logging, metrics, tracing) to a function.

**Parámetros:**

- `operation\_name`: Name of the operation (defaults to function name)

**Retorna:** Decorated function with observability

### `log\_metrics() -> dict[str, Any]`

Get current metrics values.

**Retorna:** Dictionary with current metrics

### `reset\_metrics() -> None`

Reset all metrics to zero.
