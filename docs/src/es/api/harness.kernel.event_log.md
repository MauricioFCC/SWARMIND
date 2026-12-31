<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.kernel.event_log`

Registro append-only de eventos del kernel (contrato de replay).

## `EventLogFullError(RuntimeError)`

El event log alcanzó su capacidad máxima (fail-stop, no descarte).

## `EventLog`

Registro ordenado por ``seq`` de los envelopes despachados.

### `append(kind: str, payload: Mapping[str, Any] \| None = None, \*, trace\_id: str = '', source: str = '', seq: int \| None = None) -> MessageEnvelope`

Añade un envelope al log y lo devuelve (``seq`` asignada o explícita).

**Parámetros:**

- `kind`: Tipo de mensaje.
- `payload`: Datos del mensaje.
- `trace\_id`: Correlación req/resp.
- `source`: Origen lógico.
- `seq`: Secuencia explícita (replay); por defecto la siguiente.

**Lanza:**

- `EventLogFullError`: Si está lleno y ``overflow="raise"``.

### `entries() -> tuple[MessageEnvelope, ...]`

Copia inmutable de los envelopes en orden de ``seq``.

### `replay() -> list[dict[str, Any]]`

Representación serializable del log (para diagnóstico/replay).

### `clear() -> None`

Vacía el log y reinicia la secuencia.
