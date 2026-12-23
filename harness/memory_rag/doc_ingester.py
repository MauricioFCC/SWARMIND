"""
Document chunker and ingester for RAG pipelines.
Reads .md/.py files, chunks into 20-30 line blocks, auto-tags metadata,
vectorizes, and inserts into LanceVectorStore rag_chunks collection.
"""
from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from harness.common import fallback_embedding
from harness.memory_rag.doc_converter import (
    DOC_EXTENSIONS,
    AnyDocConverter,
    DocumentConversionError,
    DocumentConverter,
)
from harness.memory_rag.doc_ingester_helpers import (
    collect_matching_files,
    create_ingest_store_and_chunker,
    empty_ingest_result,
    ingest_file,
    log_file_progress,
)
from harness.memory_rag.doc_ingester_refactor_helpers import ingest_directory_file

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Domain / tipo_doc auto-detection patterns
# ---------------------------------------------------------------------------

DOMAIN_PATTERNS: list[tuple[str, str]] = [
    (r"docs[/\\\\]dominios_negocio[/\\\\](.*?)\..*", lambda m: _slug(m.group(1))),
    (r"docs[/\\\\]arquitectura[/\\\\]", "arquitectura"),
    (r"docs[/\\\\]manual_usuario[/\\\\]", "manual_usuario"),
    (r"harness[/\\\\]orchestrator[/\\\\]", "orquestacion"),
    (r"harness[/\\\\]memory_rag[/\\\\]", "memoria_rag"),
    (r"harness[/\\\\]evolve_loop[/\\\\]", "evolucion"),
    (r"harness[/\\\\]tools_sandbox[/\\\\]", "sandbox"),
    (r"\.opencode[/\\\\]agents[/\\\\]", "agentes"),
    (r"\.opencode[/\\\\]skills[/\\\\]", "skills"),
    (r"\.opencode[/\\\\]core[/\\\\]", "core"),
    (r"\.opencode[/\\\\]config[/\\\\]", "configuracion"),
]

TIPO_DOC_PATTERNS: list[tuple[str, str]] = [
    (r"(adr|architecture decision record)", "adr"),
    (r"(schema|tabla|columna|base de datos|entidad)", "esquema_bd"),
    (r"(api|endpoint|ruta|route|http)", "api_endpoint"),
    (r"(regla|rule|norma|debe|must|requisito)", "regla_negocio"),
    (r"(interfaz|ui|componente|pantalla|widget)", "interfaz_ui"),
    (r"(test|prueba|spec|assert)", "test"),
    (r"(clase|class|def |funcion|metodo)", "codigo_fuente"),
    (r"(config|configuracion|setting|yml|yaml|json)", "configuracion"),
]

DEFAULT_TIPO_DOC = "documentacion"
DEFAULT_DOMAIN = "general"

_EXTENSION_TIPO: dict[str, str] = {
    ".py": "codigo_fuente",
    ".md": "documentacion",
    ".yml": "configuracion",
    ".yaml": "configuracion",
    ".json": "configuracion",
    # Documentos binarios convertidos a Markdown (firecrawl-anydoc)
    ".pdf": "documento",
    ".doc": "documento",
    ".docx": "documento",
    ".docm": "documento",
    ".odt": "documento",
    ".rtf": "documento",
    ".epub": "documento",
    ".ppt": "presentacion",
    ".pps": "presentacion",
    ".pot": "presentacion",
    ".pptx": "presentacion",
    ".pptm": "presentacion",
    ".ppsx": "presentacion",
    ".ppsm": "presentacion",
    ".odp": "presentacion",
    ".xls": "hoja_calculo",
    ".xlsx": "hoja_calculo",
    ".xlsm": "hoja_calculo",
    ".xlsb": "hoja_calculo",
    ".ods": "hoja_calculo",
    ".csv": "datos_tabulares",
}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9_]", "_", text.lower().strip())


@dataclass
class Chunk:
    """Chunk."""
    text: str
    source_file: str
    start_line: int
    end_line: int
    domain: str = ""
    tipo_doc: str = ""
    tags: list[str] = field(default_factory=list)
    vector: np.ndarray | None = None

    def to_metadata(self) -> dict[str, Any]:
        """To metadata."""
        return {
            "source_file": self.source_file,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "domain": self.domain,
            "tipo_doc": self.tipo_doc,
            "tags": self.tags,
        }


class DocumentChunker:
    """
    Splits text files into overlapping chunks of configurable size.
    """

    def __init__(
        self,
        chunk_size: int = 25,
        overlap: int = 3,
        embedding_fn=None,
        converter: DocumentConverter | None = None,
    ) -> None:
        """
        Inicializa el chunker con tamano de chunk y solapamiento.

        Args:
            chunk_size: Lineas por chunk (default 25).
            overlap: Solapamiento de lineas entre chunks (default 3).
            embedding_fn: Funcion de embedding para chunk_and_vectorize.
            converter: Convertidor binario->Markdown (DIP). Si None, se usa
                AnyDocConverter solo si firecrawl-anydoc esta instalado.
        """
        self.chunk_size = chunk_size
        self.overlap = overlap
        self._embedding_fn = embedding_fn or self._default_embedding
        self.converter: DocumentConverter | None = converter
        if self.converter is None:
            candidate = AnyDocConverter()
            if candidate.is_available():
                self.converter = candidate

    def chunk_file(self, filepath: str) -> list[Chunk]:
        """
        Read a file and split it into chunks.
        Returns list of Chunk objects with auto-detected metadata.

        Args:
            filepath: Ruta del archivo a trocear (texto o documento binario).

        Returns:
            Lista de Chunk; vacia si el archivo no existe, no se puede leer,
            o es binario sin converter disponible / conversion fallida.
        """
        path = Path(filepath)
        if not path.is_file():
            logger.warning("File not found: %s", filepath)
            return []

        ext = path.suffix.lower()
        tipo_doc = _EXTENSION_TIPO.get(ext, DEFAULT_TIPO_DOC)
        domain = self._detect_domain(str(path))
        tags = [domain, tipo_doc]

        lines = self._read_lines(path, ext)
        if not lines:
            return []
        return self._chunk_lines(lines, str(path), tipo_doc, domain, tags)

    def _read_lines(self, path: Path, ext: str) -> list[str]:
        """Lee lineas del archivo, convirtiendo binarios a Markdown si aplica.

        Args:
            path: Ruta del archivo.
            ext: Extension en minusculas (ej. ``.pdf``).

        Returns:
            Lista de lineas (con saltos conservados); vacia si la lectura o
            la conversion fallan, o si es binario sin converter disponible.
        """
        if ext in DOC_EXTENSIONS:
            converter = self.converter
            if converter is None:
                logger.warning(
                    "Documento binario sin converter disponible, skip: %s", path
                )
                return []
            text = self._convert_binary(path, converter)
            if text is None:
                return []
            return text.splitlines(keepends=True)

        try:
            with open(path, encoding="utf-8") as f:
                return f.readlines()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Cannot read %s: %s", path, exc)
            return []

    @staticmethod
    def _convert_binary(path: Path, converter: DocumentConverter) -> str | None:
        """Convierte un documento binario a Markdown, logueando fallos.

        Args:
            path: Ruta del documento binario.
            converter: Convertidor inyectado (AnyDocConverter o mock).

        Returns:
            Texto Markdown convertido, o None si la conversion fallo.
        """
        try:
            text = converter.convert(path)
        except DocumentConversionError as exc:
            logger.warning("Conversion fallida: %s", exc)
            return None
        except Exception as exc:  # noqa: BLE001
            logger.warning("Conversion inesperada de %s: %s", path, exc)
            return None
        if not isinstance(text, str):
            logger.warning("Conversion devolvio tipo invalido para %s", path)
            return None
        return text

    def _chunk_lines(
        self,
        lines: list[str],
        source_file: str,
        tipo_doc: str,
        domain: str,
        tags: list[str],
    ) -> list[Chunk]:
        """Trocea lineas en chunks solapados con metadatos auto-detectados.

        Args:
            lines: Lineas del documento.
            source_file: Ruta original del archivo.
            tipo_doc: Tipo de documento por extension.
            domain: Dominio detectado por ruta.
            tags: Tags base (domain + tipo_doc).

        Returns:
            Lista de Chunk resultantes.
        """
        chunks: list[Chunk] = []
        i = 0
        while i < len(lines):
            end = min(i + self.chunk_size, len(lines))
            chunk_text = "".join(lines[i:end]).strip()
            if chunk_text:
                chunks.append(self._make_chunk(chunk_text, source_file, i + 1, end, domain, tags, tipo_doc))
            i += self.chunk_size - self.overlap
        return chunks

    def _make_chunk(
        self, chunk_text: str, source_file: str, start_line: int,
        end_line: int, domain: str, tags: list[str], tipo_doc: str,
    ) -> Chunk:
        """Construye un Chunk refinando el tipo_doc segun su contenido.

        Args:
            chunk_text: Texto del chunk ya recortado.
            source_file: Ruta original del archivo.
            start_line: Linea inicial (1-based).
            end_line: Linea final (1-based).
            domain: Dominio detectado.
            tags: Tags base del archivo.
            tipo_doc: Tipo de documento por extension.

        Returns:
            Chunk con metadatos y tipo efectivo.
        """
        content_tipo = self._detect_tipo_doc(chunk_text)
        effective_tipo = content_tipo if content_tipo != DEFAULT_TIPO_DOC else tipo_doc
        return Chunk(
            text=chunk_text,
            source_file=source_file,
            start_line=start_line,
            end_line=end_line,
            domain=domain,
            tipo_doc=effective_tipo,
            tags=list(set(tags + [effective_tipo])),
        )

    def chunk_and_vectorize(self, filepath: str) -> list[Chunk]:
        """Chunk a file and compute embeddings for each chunk."""
        chunks = self.chunk_file(filepath)
        for chunk in chunks:
            chunk.vector = self._embedding_fn(chunk.text)
        return chunks

    @staticmethod
    def _detect_domain(filepath: str) -> str:
        for pattern, result in DOMAIN_PATTERNS:
            m = re.search(pattern, filepath, re.IGNORECASE)
            if m:
                return result(m) if callable(result) else result
        return DEFAULT_DOMAIN

    @staticmethod
    def _detect_tipo_doc(text: str) -> str:
        text_lower = text.lower()[:2000]
        for pattern, tipo in TIPO_DOC_PATTERNS:
            if re.search(pattern, text_lower):
                return tipo
        return DEFAULT_TIPO_DOC

    @staticmethod
    def _default_embedding(text: str) -> np.ndarray:
        """Delega en harness.common.fallback_embedding."""
        return fallback_embedding(text)


#: Tamaño máximo del binario original que se adjunta como blob (8 MiB).
_BLOB_MAX_BYTES = 8 * 1024 * 1024


def attach_source_blob(
    store: Any,
    collection: str,
    record_id: str,
    source: Path,
    max_bytes: int = _BLOB_MAX_BYTES,
) -> str | None:
    """Adjunta el binario original (PDF/imagen) al registro como blob.

    Args:
        store: Store con ``attach_blob`` (RuscaDB); si no lo tiene, no-op.
        collection: Colección del registro.
        record_id: Id lógico insertado.
        source: Archivo original.
        max_bytes: Límite para no inflar la base; por encima se omite.

    Returns:
        Hash del blob o ``None`` si no aplica/se omite.
    """
    attach = getattr(store, "attach_blob", None)
    if not callable(attach) or not record_id:
        return None
    try:
        if source.stat().st_size > max_bytes:
            logger.info("Blob omitido (> %d bytes): %s", max_bytes, source.name)
            return None
        return str(attach(collection, record_id, source.read_bytes()))
    except OSError as exc:
        logger.warning("No se pudo adjuntar blob %s: %s", source, exc)
        return None


def _ingest_root_dir(
    store: Any, chunker: DocumentChunker, abs_dir: Path, stats: dict[str, int]
) -> None:
    """Procesa todos los .md/.py de un directorio, contabilizando errores.

    Args:
        store: Store destino de los vectores.
        chunker: Chunker para trocear y vectorizar cada archivo.
        abs_dir: Directorio absoluto a escanear.
        stats: Contadores mutables de la ingesta.
    """
    for fpath in sorted(abs_dir.rglob("*")):
        if fpath.suffix.lower() not in (".md", ".py") or fpath.name == ".gitkeep":
            continue
        try:
            ingest_directory_file(store, chunker, fpath, stats, attach_source_blob)
        except Exception as exc:  # noqa: BLE001
            logger.error("Error processing %s: %s", fpath, exc)
            stats["errors"] += 1


def ingest_directory(
    store,
    root_dirs: list[str],
    chunker: DocumentChunker | None = None,
) -> dict[str, int]:
    """Ingesta .md y .py de directorios en rag_chunks.

    Args:
        store: RuscaDBStore (o adaptador VectorStorePort).
        root_dirs: Directorios relativos a la raiz del proyecto.
        chunker: DocumentChunker (si None se crea uno).

    Returns:
        Dict con files_processed, chunks_inserted y errors.
    """
    if chunker is None:
        chunker = DocumentChunker()
    project_root = Path(__file__).parent.parent.parent  # raiz del proyecto
    stats = {"files_processed": 0, "chunks_inserted": 0, "errors": 0}
    for rel_dir in root_dirs:
        abs_dir = project_root / rel_dir
        if not abs_dir.is_dir():
            logger.warning("Directory not found: %s", abs_dir)
            continue
        _ingest_root_dir(store, chunker, abs_dir, stats)
    return stats


# ---------------------------------------------------------------------------
# High-level convenience: scan a directory tree and ingest everything
# ---------------------------------------------------------------------------

# Source file extensions recognised for RAG ingestion.
# DOC_EXTENSIONS se incluyen: sin converter el chunker las omite con warning
# (no rompe el pipeline); con firecrawl-anydoc se convierten a Markdown.
RAG_EXTENSIONS: set = {
    ".py", ".rs", ".go", ".ts", ".tsx", ".js", ".jsx",
    ".md", ".yaml", ".yml", ".toml", ".json", ".sql",
} | set(DOC_EXTENSIONS)

# Directories always excluded from ingestion
# (harness/ y .opencode/ se ingieren por separado; el scan automatico los omite)
RAG_EXCLUDE: set = {
    "node_modules", "target", ".git", "__pycache__",
    ".venv", "venv", "env", ".env", "dist", "build",
    "harness",  # ya ingerido por el sistema
}


def ingest_project_directory(
    directory: str, extensions: set | None = None,
    exclude_dirs: set | None = None, chunk_size: int = 25,
    overlap: int = 3, show_progress: bool = True, include_docs: bool = False,
) -> dict[str, Any]:
    """Escanea un directorio, vectoriza e inserta archivos en rag_chunks."""
    exts = set(extensions or RAG_EXTENSIONS)
    if include_docs:
        exts |= set(DOC_EXTENSIONS)
    skip_dirs = exclude_dirs or RAG_EXCLUDE
    root = Path(directory).resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"Directory not found: {root}")
    store, chunker = create_ingest_store_and_chunker(chunk_size, overlap, DocumentChunker)
    stats: dict[str, Any] = {"files_processed": 0, "chunks_inserted": 0, "errors": 0}
    start = time.time()
    files = collect_matching_files(root, exts, skip_dirs)
    if not files:
        return empty_ingest_result(stats, start)
    total = len(files)
    for idx, fpath in enumerate(files, start=1):
        try:
            ingest_file(chunker, store, fpath, stats, DOC_EXTENSIONS, attach_source_blob)
            if show_progress:
                log_file_progress(idx, total, fpath, root, stats["chunks_inserted"])
        except Exception as exc:  # noqa: BLE001
            logger.error("  Error processing %s: %s", fpath, exc)
            stats["errors"] += 1
    stats["elapsed_s"] = round(time.time() - start, 2)
    return stats


if __name__ == "__main__":
    import sys
    sys.path.insert(1, str(Path(__file__).parent.parent.parent))

    from harness.memory_rag.lance_vector_store import LanceVectorStore

    store = LanceVectorStore()
    chunker = DocumentChunker(chunk_size=25, overlap=3)

    dirs_to_scan = ["docs", "harness", ".opencode"]
    logger.info(f"Ingestando documentos desde: {dirs_to_scan}")
    stats = ingest_directory(store, dirs_to_scan, chunker)
    logger.info(f"Resultados: {stats}")
