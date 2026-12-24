<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.review_rules`

review\_rules.py — Correcciones recurrentes convertidas en checks deterministas.

## `EnforcementLayer(str, Enum)`

Capa de la pirámide inversa de confianza donde vive la regla.

## `ReviewRule`

Regla determinista derivada de una corrección recurrente de review.

## `Finding`

Hallazgo de una regla en un archivo.

### `scan\_text(path: str, text: str, rules: Sequence[ReviewRule] = DEFAULT\_RULES) -> list[Finding]`

Escanea un texto con las reglas (determinista, sin I/O).

### `scan\_paths(roots: Iterable[Path \| str], rules: Sequence[ReviewRule] = DEFAULT\_RULES) -> list[Finding]`

Escanea archivos/directorios y devuelve los hallazgos.

### `render\_findings(findings: Sequence[Finding]) -> str`

Renderiza los hallazgos como líneas ``path:line [ID] mensaje``.
