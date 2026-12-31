<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.attachment_gate`

attachment\_gate.py — Attachments: admit + verify-on-read, fail-closed (ADR-0098).

## `AttachmentRecord`

Registro de admision de un attachment.

### `admit\_attachment(path: str \| Path) -> AttachmentRecord`

Admite un archivo registrando su digest (fail si no existe).

**Parámetros:**

- `path`: Archivo a admitir.

**Retorna:** AttachmentRecord con digest y tamano.

**Lanza:**

- `FileNotFoundError`: Si no existe (WHAT+WHY+WHERE).

### `verify\_attachment(record: AttachmentRecord) -> bool`

Verifica que el archivo no cambio desde admit (fail-closed).

**Parámetros:**

- `record`: Registro de admision.

**Retorna:** True si digest y tamano coinciden; False en cualquier cambio

**Retorna:** (swap, append, truncate) o si desaparecio.
