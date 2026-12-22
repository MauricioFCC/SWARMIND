# mypy: ignore-errors
"""Helpers de ingesta para ``doc_ingester`` (extraidos por regla AGR)."""
from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)


def relpath(path: Path, anchor: Path) -> str:
    """Retorna una ruta relativa corta para mostrar en logs."""
    try:
        return str(path.relative_to(anchor))
    except ValueError:
        return path.name


def create_ingest_store_and_chunker(
    chunk_size: int, overlap: int, chunker_cls: Any,
) -> tuple[Any, Any]:
    """Crea LanceVectorStore y el chunker para la ingesta."""
    from harness.memory_rag.lance_vector_store import LanceVectorStore

    return LanceVectorStore(), chunker_cls(chunk_size=chunk_size, overlap=overlap)


def collect_matching_files(root: Path, exts: set, skip_dirs: set) -> list[Path]:
    """Recolecta archivos que cumplen extension y filtros de exclusion."""
    files: list[Path] = []
    for fpath in sorted(root.rglob("*")):
        if any(part in skip_dirs for part in fpath.parts):
            continue
        if any(part.startswith(".") for part in fpath.parts):
            continue
        if not fpath.is_file():
            continue
        if fpath.suffix.lower() not in exts:
            continue
        if fpath.name == ".gitkeep":
            continue
        files.append(fpath)
    return files


def empty_ingest_result(stats: dict[str, Any], start: float) -> dict[str, Any]:
    """Registra tiempo transcurrido y retorna stats cuando no hay archivos."""
    logger.info("  No se encontraron archivos fuente para ingerir.")
    stats["elapsed_s"] = time.time() - start
    return stats


def ingest_file(
    chunker: Any, store: Any, fpath: Path, stats: dict[str, Any],
    doc_extensions: set, attach_blob_fn: Any,
) -> None:
    """Trocea, vectoriza e inserta un archivo actualizando stats."""
    chunks = chunker.chunk_and_vectorize(str(fpath))
    stats["files_processed"] += 1
    if not chunks:
        return
    vectors = np.array([c.vector for c in chunks if c.vector is not None])
    metadata_list = [c.to_metadata() for c in chunks if c.vector is not None]
    if vectors.size == 0:
        return
    ids = store.insert("rag_chunks", vectors, metadata_list)
    if ids and fpath.suffix.lower() in doc_extensions:
        attach_blob_fn(store, "rag_chunks", ids[0], fpath)
    stats["chunks_inserted"] += len(chunks)


def log_file_progress(
    idx: int, total: int, fpath: Path, root: Path, inserted: int,
) -> None:
    """Registra progreso de ingesta de un archivo."""
    logger.info(
        "  [%d/%d] %s → chunk %d",
        idx, total, relpath(fpath, root), inserted,
    )
