<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.ratchet`

Utilidades comunes de ratchets (deuda que solo puede bajar).

### `load\_counts(path: Path) -> dict[str, int]`

Lee un baseline JSON de conteos enteros.

### `write\_counts(path: Path, counts: Mapping[str, int]) -> None`

Escribe un baseline JSON de conteos de forma determinista.

### `evaluate\_increase(counts: Mapping[str, int], baseline: Mapping[str, int], \*, label: str = '') -> list[str]`

Compara conteos contra el baseline y reporta solo subidas.
