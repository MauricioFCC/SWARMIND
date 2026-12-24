<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.doc_ingester_refactor_helpers`

Helpers de ingesta por archivo para ``doc\_ingester`` (extraidos por AGR).

### `ingest\_directory\_file(store: Any, chunker: Any, fpath: Path, stats: dict[str, int], attach\_blob\_fn: Any) -> None`

Trocea, vectoriza e inserta un archivo de directorio en ``rag\_chunks``.
