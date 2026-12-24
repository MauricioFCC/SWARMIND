<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.db.migrate_discovery`

DB Migration Discovery — Descubrimiento recursivo de colecciones y schemas.

### `discover\_collections\_recursive(db\_path: str) -> list[str]`

Descubre colecciones LanceDB recursivamente.

### `detect\_format(db\_path: str, current\_collections: dict[str, Any]) -> dict[str, Any]`

Inspecciona una base LanceDB y la compara con las colecciones actuales.

### `probe\_db(path: str) -> dict[str, Any] \| None`

Intenta abrir path como base LanceDB.
