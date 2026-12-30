<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.knowledge_catalog_refs`

Verificacion de referencias ``local://DEV-SPACE`` del catalogo.

### `missing\_local\_refs(urls: Iterable[str], dev\_space\_root: Path) -> list[str]`

Lista las refs ``local://DEV-SPACE/...`` ausentes o invalidas.

**Parámetros:**

- `urls`: URLs del seed a comprobar.
- `dev\_space\_root`: Raiz local de ``DEV-SPACE``.

**Retorna:** URLs faltantes en el mismo orden de entrada; otras ``local://`` se

**Retorna:** ignoran porque no dependen de ``DEV-SPACE``.
