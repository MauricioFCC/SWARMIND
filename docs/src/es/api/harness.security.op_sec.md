<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.op_sec`

op\_sec.py — Higiene operativa defensiva (deep-docs, ADR-0098).

### `scrub\_secrets(text: str) -> str`

Enmascara valores sensibles dejando la clave visible.

### `secure\_tmpdir(path: str \| Path) -> Path`

Crea un directorio temporal solo-owner (0700).

### `current\_mode(path: Path) -> int`

Modo POSIX actual (para tests/auditoria).
