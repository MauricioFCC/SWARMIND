<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.doc_ingester_helpers`

Helpers de ingesta para ``doc\_ingester`` (extraidos por regla AGR).

### `relpath(path: Path, anchor: Path) -> str`

Retorna una ruta relativa corta para mostrar en logs.

### `create\_ingest\_store\_and\_chunker(chunk\_size: int, overlap: int, chunker\_cls: Any) -> tuple[Any, Any]`

Crea LanceVectorStore y el chunker para la ingesta.

### `collect\_matching\_files(root: Path, exts: set[str], skip\_dirs: set[str]) -> list[Path]`

Recolecta archivos que cumplen extension y filtros de exclusion.

### `empty\_ingest\_result(stats: dict[str, Any], start: float) -> dict[str, Any]`

Registra tiempo transcurrido y retorna stats cuando no hay archivos.

### `ingest\_file(chunker: Any, store: Any, fpath: Path, stats: dict[str, Any], doc\_extensions: set[str], attach\_blob\_fn: Any) -> None`

Trocea, vectoriza e inserta un archivo actualizando stats.

### `log\_file\_progress(idx: int, total: int, fpath: Path, root: Path, inserted: int) -> None`

Registra progreso de ingesta de un archivo.
