<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.turbovec_adapter`

turbovec\_adapter.py — Adapter experimental turbovec (Search 9-13, ADR-0081).

### `is\_available() -> bool`

True si el binario turbovec esta en PATH.

**Retorna:** Disponibilidad del backend experimental.

### `filter\_allowlist(paths: list[str], allow: tuple[str, ...]) -> list[str]`

Filtra paths por prefijos allowlist (documentos objetivo/recientes).

**Parámetros:**

- `paths`: Rutas candidatas.
- `allow`: Prefijos permitidos (p. ej. ("specs/", "plan/")).

**Retorna:** Rutas que empiezan por algun prefijo (orden preservado).

## `TurboVecAdapter`

Adapter de busqueda turbovec con degradacion graceful.

### `search(query: str, top\_k: int = 5) -> list[str]`

Busca con turbovec (vacio si no disponible).

**Parámetros:**

- `query`: Consulta (no vacia).
- `top\_k`: Maximo de hits.

**Retorna:** Paths matcheados (o [] sin binario).

**Lanza:**

- `ValueError`: Si la query esta vacia o top\_k no positivo.
