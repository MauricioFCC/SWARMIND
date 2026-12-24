<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.principles`

principles.py — Los 24 principios de pstack mapeados a la SSOT de SWARMIND.

## `Principle`

Principio con nombre y sus códigos N1.

### `unmapped\_principles() -> tuple[str, ...]`

Principios sin ningún código N1.

**Retorna:** Nombres sin mapeo (vacío si todos están cubiertos).

### `principles\_for(code: str) -> tuple[Principle, ...]`

Principios que gobiernan un código N1.

**Parámetros:**

- `code`: Código N1 (p. ej. ``GATE``).

**Retorna:** Principios que citan ese código.

### `principle(name: str) -> Principle \| None`

Busca un principio por nombre.

**Parámetros:**

- `name`: Nombre kebab-case.

**Retorna:** El principio o ``None``.

### `render\_table() -> str`

Renderiza el mapa principio → códigos como markdown.

**Retorna:** Tabla determinista (sin fecha ni rutas).
