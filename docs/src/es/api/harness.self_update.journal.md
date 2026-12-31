<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.self_update.journal`

Journal JSONL append-only + audit de monotonicidad (ADR-0010 anti-rollback).

### `append\_log(entry: dict, log\_path: Path) -> None`

Agrega UNA linea JSON al journal append-only (crea padres).

### `audit\_log(log\_path: Path) -> list[str]`

Violaciones de monotonicidad/reversion en el journal (lista vacia = OK).

**Parámetros:**

- `log\_path`: Ruta del journal JSONL append-only.

**Retorna:** Descripciones de violacion; vacio si el historial es monotono.

### `max\_seen\_version(log\_path: Path) -> tuple[int, ...]`

Cota historica maxima (ADR-0010 max\_seen) derivada del journal.
