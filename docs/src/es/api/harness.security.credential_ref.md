<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.credential_ref`

credential\_ref.py — Secretos por referencia nominal (deep-docs, ADR-0098).

## `CredentialStore`

Store en memoria de secretos por nombre (sin persistencia).

### `register(name: str, value: str) -> None`

Registra (o rota) un secreto por nombre.

### `describe(name: str) -> str`

Describe UI-safe (nombre + estado, jamas el valor).

### `resolve\_credential(store: CredentialStore, name: str) -> str`

Resuelve el valor actual por operacion (sin cache).
