<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.self_update.versions`

Versiones semver compartidas de auto-actualizacion (spec self-update.md).

### `fmt\_version(version: tuple[int, ...]) -> str`

Formatea (0, 2, 0) -> '0.2.0' para logs legibles.

### `parse\_semver(texto: str) -> tuple[int, ...] \| None`

Convierte 'v1.2.3-rc1' -> (1, 2, 3); None si no hay digitos utiles.

**Parámetros:**

- `texto`: Version cruda (pyproject, git describe o entrada de log).

**Retorna:** Tupla a 3+ componentes normalizada, o None si es ilegible.
