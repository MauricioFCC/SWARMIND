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

**Parámetros:**

- `filepath`: Ruta del archivo a trocear (texto o documento binario).

**Retorna:** Lista de Chunk; vacia si el archivo no existe, no se puede leer,

**Retorna:** o es binario sin converter disponible / conversion fallida.

### `chunk\_and\_vectorize(filepath: str) -> list[Chunk]`

Chunk a file and compute embeddings for each chunk.

### `attach\_source\_blob(store: Any, collection: str, record\_id: str, source: Path, max\_bytes: int = \_BLOB\_MAX\_BYTES) -> str \| None`

Adjunta el binario original (PDF/imagen) al registro como blob.

**Parámetros:**

- `store`: Store con ``attach\_blob`` (RuscaDB); si no lo tiene, no-op.
- `collection`: Colección del registro.
- `record\_id`: Id lógico insertado.
- `source`: Archivo original.
- `max\_bytes`: Límite para no inflar la base; por encima se omite.

**Retorna:** Hash del blob o ``None`` si no aplica/se omite.

### `ingest\_directory(store, root\_dirs: list[str], chunker: DocumentChunker \| None = None) -> dict[str, int]`

Ingesta .md y .py de directorios en rag\_chunks.

**Parámetros:**

- `store`: RuscaDBStore (o adaptador VectorStorePort).
- `root\_dirs`: Directorios relativos a la raiz del proyecto.
- `chunker`: DocumentChunker (si None se crea uno).

**Retorna:** Dict con files\_processed, chunks\_inserted y errors.

### `ingest\_project\_directory(directory: str, extensions: set \| None = None, exclude\_dirs: set \| None = None, chunk\_size: int = 25, overlap: int = 3, show\_progress: bool = True, include\_docs: bool = False) -> dict[str, Any]`

Escanea un directorio, vectoriza e inserta archivos en rag\_chunks.
