<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.credential_ref`

credential\_ref.py — Secretos por referencia nominal (deep-docs, ADR-0098).

## `CredentialStore`

Store en memoria de secretos por nombre (sin persistencia).

### `register(name: str, value: str) -> None`

Registra (o rota) un secreto por nombre.

**Parámetros:**

- `name`: Referencia `<scope/id>` (no vacia).
- `value`: Secreto (no se loguea jamas).

**Lanza:**

- `ValueError`: Si el nombre esta vacio (WHAT+WHY+WHERE).

### `describe(name: str) -> str`

Describe UI-safe (nombre + estado, jamas el valor).

**Parámetros:**

- `name`: Referencia a describir.

**Retorna:** Texto sin secretos (o "desconocida").

### `resolve\_credential(store: CredentialStore, name: str) -> str`

Resuelve el valor actual por operacion (sin cache).

**Parámetros:**

- `store`: Store con el secreto.
- `name`: Referencia a resolver.

**Retorna:** Valor vigente (post-rotacion si hubo).

**Lanza:**

- `KeyError`: Si la referencia no existe (WHAT+WHY+WHERE).
