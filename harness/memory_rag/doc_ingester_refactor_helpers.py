"""Helpers de ingesta por archivo para ``doc_ingester`` (extraidos por AGR).

Submodulo hermano creado para mantener ``doc_ingester.py`` bajo 500 lineas.
No forma parte de la API publica; ``doc_ingester`` lo consume internamente.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from harness.memory_rag.doc_converter import DOC_EXTENSIONS


def ingest_directory_file(
    store: Any, chunker: Any, fpath: Path,
    stats: dict[str, int], attach_blob_fn: Any,
) -> None:
    """Trocea, vectoriza e inserta un archivo de directorio en ``rag_chunks``.

    Args:
        store: Store con ``insert`` (RuscaDBStore o adaptador).
        chunker: Chunker con ``chunk_and_vectorize``.
        fpath: Archivo a ingerir.
        stats: Contadores mutables de la ingesta.
        attach_blob_fn: Funcion para adjuntar el binario original si aplica.

    Raises:
        Exception: Propaga fallos de troceado/insercion al llamador.
    """
    chunks = chunker.chunk_and_vectorize(str(fpath))
    stats["files_processed"] += 1
    if not chunks:
        return
    vectors = np.array([c.vector for c in chunks if c.vector is not None])
    metadata_list = [c.to_metadata() for c in chunks if c.vector is not None]
    if vectors.size == 0:
        return
    ids = store.insert("rag_chunks", vectors, metadata_list)
    if ids and fpath.suffix.lower() in DOC_EXTENSIONS:
        attach_blob_fn(store, "rag_chunks", ids[0], fpath)
    stats["chunks_inserted"] += len(chunks)
