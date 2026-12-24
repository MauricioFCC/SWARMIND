<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.test_selector`

Seleccion incremental de tests por imports (alternativa sin deps a testmon).

### `select\_tests(root: Path, changed: Sequence[str]) -> list[str]`

Devuelve los tests afectados por ``changed`` segun imports AST.

### `parse\_porcelain(output: str) -> list[str]`

Extrae rutas cambiadas de ``git status --porcelain``.
