<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.doc_ingester`

Document chunker and ingester for RAG pipelines.

## `Chunk`

Chunk.

### `to\_metadata() -> dict[str, Any]`

To metadata.

## `DocumentChunker`

Splits text files into overlapping chunks of configurable size.

### `chunk\_file(filepath: str) -> list[Chunk]`

Read a file and split it into chunks.

### `chunk\_and\_vectorize(filepath: str) -> list[Chunk]`

Chunk a file and compute embeddings for each chunk.

### `attach\_source\_blob(store: Any, collection: str, record\_id: str, source: Path, max\_bytes: int = \_BLOB\_MAX\_BYTES) -> str \| None`

Adjunta el binario original (PDF/imagen) al registro como blob.

### `ingest\_directory(store, root\_dirs: list[str], chunker: DocumentChunker \| None = None) -> dict[str, int]`

Ingesta .md y .py de directorios en rag\_chunks.

### `ingest\_project\_directory(directory: str, extensions: set \| None = None, exclude\_dirs: set \| None = None, chunk\_size: int = 25, overlap: int = 3, show\_progress: bool = True, include\_docs: bool = False) -> dict[str, Any]`

Escanea un directorio, vectoriza e inserta archivos en rag\_chunks.
