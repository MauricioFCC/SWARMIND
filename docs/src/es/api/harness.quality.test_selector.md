<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.test_selector`

Seleccion incremental de tests por imports (alternativa sin deps a testmon).

### `select\_tests(root: Path, changed: Sequence[str]) -> list[str]`

Devuelve los tests afectados por ``changed`` segun imports AST.

**Parámetros:**

- `root`: Raiz del repo.
- `changed`: Rutas relativas de archivos cambiados.

**Retorna:** Lista ordenada de tests relativos a ``root``; vacia si no hay impacto

**Retorna:** o ningun archivo cambiado mapea a un test.

### `parse\_porcelain(output: str) -> list[str]`

Extrae rutas cambiadas de ``git status --porcelain``.

**Parámetros:**

- `output`: Salida del comando git.

**Retorna:** Lista ordenada de rutas relativas unicas.
