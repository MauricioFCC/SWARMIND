<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.op_sec`

op\_sec.py — Higiene operativa defensiva (deep-docs, ADR-0098).

### `scrub\_secrets(text: str) -> str`

Enmascara valores sensibles dejando la clave visible.

**Parámetros:**

- `text`: Texto de log con posibles secretos.

**Retorna:** Texto con valores reemplazados por "\*\*\*".

### `secure\_tmpdir(path: str \| Path) -> Path`

Crea un directorio temporal solo-owner (0700).

**Parámetros:**

- `path`: Ruta a crear (padres incluidos).

**Retorna:** Path creado con modo 0700 (en POSIX; en Windows se crea sin

**Retorna:** modo pero aislado por ACL de usuario).

### `current\_mode(path: Path) -> int`

Modo POSIX actual (para tests/auditoria).

**Parámetros:**

- `path`: Ruta a inspeccionar.

**Retorna:** Modo (st\_mode & 0o777).
