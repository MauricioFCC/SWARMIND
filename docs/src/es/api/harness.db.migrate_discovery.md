<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.db.migrate_discovery`

DB Migration Discovery — Descubrimiento recursivo de colecciones y schemas.

### `discover\_collections\_recursive(db\_path: str) -> list[str]`

Descubre colecciones LanceDB recursivamente.

**Parámetros:**

- `db\_path`: Ruta a la base de datos LanceDB

**Retorna:** Lista de nombres de colecciones

### `detect\_format(db\_path: str, current\_collections: dict[str, Any]) -> dict[str, Any]`

Inspecciona una base LanceDB y la compara con las colecciones actuales.

**Parámetros:**

- `db\_path`: Ruta a la base de datos LanceDB
- `current\_collections`: Dict de colecciones actuales (DEFAULT\_COLLECTIONS)

**Retorna:** Dict con status, collections, differences

### `probe\_db(path: str) -> dict[str, Any] \| None`

Intenta abrir path como base LanceDB.
