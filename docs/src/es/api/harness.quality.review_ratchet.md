<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.review_ratchet`

Conteo de hallazgos de ``review\_rules`` por regla (SP-20).

### `count\_findings(findings: Iterable[Finding]) -> dict[str, int]`

Cuenta hallazgos por ``rule\_id`` con claves estables y ordenadas.

### `scan\_counts(paths: Sequence[str \| Path], \*, root: Path) -> dict[str, int]`

Escanea rutas y devuelve el conteo de hallazgos por regla.

### `baseline\_snapshot(counts: Mapping[str, int]) -> dict[str, int]`

Normaliza un mapa de conteos para persistirlo como baseline.
