"""Benchmark: Memoria y RAG."""
from __future__ import annotations

import time
from typing import Any

import numpy as np

from harness.memory_rag.lance_vector_store import LanceVectorStore


def bench_memory() -> dict[str, Any]:
    """Ejecuta el benchmark de inserción y búsqueda vectorial en memoria.

    Returns:
        Dict con métricas de tiempos, throughput y QPS.
    """
    tmpdir, store = _memory_store()
    metrics = _run_memory_bench(store)
    import shutil
    shutil.rmtree(tmpdir, ignore_errors=True)
    return metrics


def _memory_store() -> tuple[str, LanceVectorStore]:
    """Crea el almacén LanceDB temporal en modo in-memory.

    Returns:
        Tupla (tmpdir, store) listo para el benchmark.
    """
    import tempfile
    from pathlib import Path
    tmpdir = tempfile.mkdtemp()
    store = LanceVectorStore(db_path=str(Path(tmpdir) / "bench.lancedb"), allow_fallback=True)
    return tmpdir, store


def _metadata_item(i: int) -> dict[str, Any]:
    """Construye el metadato de un documento sintético del benchmark.

    Args:
        i: Índice del documento.

    Returns:
        Dict de metadatos para el chunk ``i``.
    """
    return {
        "source_file": f"doc_{i}.py", "start_line": 0, "end_line": 10,
        "domain": "test", "tipo_doc": "code", "tags": ["t"],
    }


def _run_memory_bench(store: LanceVectorStore) -> dict[str, Any]:
    """Ejecuta inserción y búsquedas midiendo tiempos y throughput.

    Args:
        store: Almacén vectorial ya inicializado.

    Returns:
        Dict con métricas del benchmark de memoria.
    """
    n = 100
    dim = 384
    vectors = np.random.randn(n, dim).astype(np.float32)
    vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    metadata = [_metadata_item(i) for i in range(n)]
    t0 = time.perf_counter()
    store.insert("rag_chunks", vectors, metadata)
    t_insert = time.perf_counter() - t0
    n_q = 20
    t0 = time.perf_counter()
    for _ in range(n_q):
        store.search("rag_chunks", vectors[0], top_k=5)
    t_search = time.perf_counter() - t0
    return _memory_result(n, n_q, t_insert, t_search)


def _memory_result(
    n: int, n_q: int, t_insert: float, t_search: float
) -> dict[str, Any]:
    """Arma el dict de métricas del benchmark de memoria.

    Args:
        n: Número de vectores insertados.
        n_q: Número de búsquedas realizadas.
        t_insert: Tiempo total de inserción en segundos.
        t_search: Tiempo total de búsqueda en segundos.

    Returns:
        Dict con tiempos, throughput y QPS redondeados.
    """
    return {
        "name": "Memory Operations",
        "insert_time_ms": round(t_insert * 1000, 2),
        "insert_throughput": round(n / t_insert, 1) if t_insert > 0 else 0,
        "search_avg_ms": round(t_search / n_q * 1000, 2),
        "search_qps": round(n_q / t_search, 1) if t_search > 0 else 0,
        "vectors_stored": n,
    }
