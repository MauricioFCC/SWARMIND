<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.write_actor`

Actor y batcher de escritura single-writer (Spec ruscadb-async-io).

## `MemoryBackpressureError(RuntimeError)`

La cola del actor de escritura esta llena (backpressure explicito).

## `WriteActor`

Actor de escritura: un hilo dedicado y una cola acotada.

### `submit(func: Any, \*args: Any, timeout: float = 30.0, \*\*kwargs: Any) -> Any`

Ejecuta ``func`` en el hilo del actor y espera el resultado.

### `close(timeout: float = 5.0) -> None`

Detiene el actor tras vaciar la cola (idempotente).

## `WriteBatcher`

Coalesce inserciones en lotes antes de tocar el motor.

### `submit(collection: str, vectors: Any, metadata: list[dict[str, Any]], texts: list[str] \| None = None, timeout: float = 30.0) -> list[str]`

Encola un insert y espera sus ids (flushea al alcanzar el lote).

### `flush() -> int`

Fuerza el flush de todos los lotes pendientes.
