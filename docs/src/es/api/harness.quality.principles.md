<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.principles`

principles.py — Los 24 principios de pstack mapeados a la SSOT de SWARMIND.

## `Principle`

Principio con nombre y sus códigos N1.

### `unmapped\_principles() -> tuple[str, ...]`

Principios sin ningún código N1.

### `principles\_for(code: str) -> tuple[Principle, ...]`

Principios que gobiernan un código N1.

### `principle(name: str) -> Principle \| None`

Busca un principio por nombre.

### `render\_table() -> str`

Renderiza el mapa principio → códigos como markdown.
