<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.knowledge_catalog_usage`

Registro de uso del catálogo de conocimiento (ciclo de vida).

## `UsageRecord`

Una consulta registrada y su resultado.

### `to\_dict() -> dict[str, object]`

Serializa el registro a un dict JSON.

### `usage\_path(index\_path: Path \| None) -> Path \| None`

Ruta del JSONL de uso, hermana del índice del catálogo.

### `append\_usage(path: Path, record: UsageRecord) -> Path`

Añade un registro al JSONL (crea el directorio si falta).

### `read\_usage(path: Path \| None) -> list[UsageRecord]`

Lee el JSONL de uso, ignorando líneas corruptas.

### `summarize\_usage(records: list[UsageRecord], top: int = 5) -> dict[str, object]`

Resume el uso: total, por resultado, top de entradas y gaps abiertos.
