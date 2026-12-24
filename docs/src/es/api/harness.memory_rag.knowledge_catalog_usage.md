<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.knowledge_catalog_usage`

Registro de uso del catálogo de conocimiento (ciclo de vida).

## `UsageRecord`

Una consulta registrada y su resultado.

### `to\_dict() -> dict[str, object]`

Serializa el registro a un dict JSON.

### `usage\_path(index\_path: Path \| None) -> Path \| None`

Ruta del JSONL de uso, hermana del índice del catálogo.

**Parámetros:**

- `index\_path`: Ruta del índice (``knowledge\_catalog.index.json``).

**Retorna:** Ruta del JSONL, o ``None`` si el catálogo es en memoria.

### `append\_usage(path: Path, record: UsageRecord) -> Path`

Añade un registro al JSONL (crea el directorio si falta).

**Parámetros:**

- `path`: Ruta del JSONL.
- `record`: Registro a añadir.

**Retorna:** La misma ruta (para encadenar).

**Lanza:**

- `OSError`: Si no se puede escribir.

### `read\_usage(path: Path \| None) -> list[UsageRecord]`

Lee el JSONL de uso, ignorando líneas corruptas.

**Parámetros:**

- `path`: Ruta del JSONL (``None`` o inexistente => ``[]``).

**Retorna:** Registros válidos en orden de escritura.

### `summarize\_usage(records: list[UsageRecord], top: int = 5) -> dict[str, object]`

Resume el uso: total, por resultado, top de entradas y gaps abiertos.

**Parámetros:**

- `records`: Registros leídos del JSONL.
- `top`: Número de entradas/gaps a listar.

**Retorna:** Dict con ``total``, ``by\_outcome``, ``top\_ids`` y ``gaps``.
