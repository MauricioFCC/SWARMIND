<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.kernel.mailbox`

Cola FIFO acotada con backpressure tipado (sin descartes silenciosos).

## `MailboxFullError(RuntimeError)`

La cola está llena: el productor debe esperar o degradar explícitamente.

## `BoundedMailbox`

Buzón FIFO acotado y thread-safe.

### `put(envelope: MessageEnvelope) -> None`

Encola un mensaje o falla con ``MailboxFullError``.

**Parámetros:**

- `envelope`: Mensaje a encolar.

**Lanza:**

- `MailboxFullError`: Si no hay capacidad disponible.

### `get() -> MessageEnvelope \| None`

Extrae el mensaje más antiguo (FIFO) o ``None`` si está vacío.

### `drain() -> list[MessageEnvelope]`

Vacía el buzón preservando el orden FIFO.

### `clear() -> None`

Descarta los mensajes pendientes (no cuenta como backpressure).
