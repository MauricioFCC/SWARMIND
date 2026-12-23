"""
Benchmark: GPU vs CPU speedup for Swarmind hot paths.

Mide el speedup real de GPU en:
1. fallback_embedding (single + batch)
2. Cosine similarity search (lance_vector_store)
3. Semantic cache comparison
4. AgentBus message embedding

Usage:
    uv run --no-sync python harness/tests/bench_gpu_speedup.py
"""

from __future__ import annotations

import logging
import time

import numpy as np

from harness.common import fallback_embedding
from harness.gpu_accel import DEVICE_NAME, GPU_MEMORY_GB, HAVE_CUDA
from harness.gpu_optimize import (
    batch_embed_messages,
    gpu_embedding,
    gpu_similarity_search,
)

logger = logging.getLogger(__name__)


def _warmup(fn, runs: int = 3) -> None:
    """Ejecuta ``fn`` varias veces para calentar caches; registra fallos esperados."""
    for _ in range(runs):
        try:
            fn()
        except Exception as exc:  # noqa: BLE001
            logger.debug("warmup fallo (esperado): %s", exc)


def _time_ms(fn, n_iter: int) -> float:
    """Mide el tiempo promedio por llamada de ``fn`` en milisegundos."""
    t0 = time.perf_counter()
    for _ in range(n_iter):
        fn()
    return (time.perf_counter() - t0) / n_iter * 1000


def bench(name: str, cpu_fn, gpu_fn, n_iter: int = 50):
    """Benchmark CPU vs GPU version of a function."""
    # CPU timing (force CPU)
    from harness.gpu_accel import force_cpu
    force_cpu()

    _warmup(cpu_fn)
    t_cpu = _time_ms(cpu_fn, n_iter)

    # GPU timing
    t_gpu = 0
    speedup = 0
    if HAVE_CUDA:
        from harness.gpu_accel import force_gpu
        force_gpu()
        _warmup(gpu_fn)
        t_gpu = _time_ms(gpu_fn, n_iter)
        speedup = t_cpu / t_gpu if t_gpu > 0 else 0

    status = ""
    print(f"  {status} {name:40s} CPU:{t_cpu:8.2f}ms  GPU:{t_gpu:8.2f}ms  x{speedup:.1f}")
    return speedup


def _bench_single_embedding() -> None:
    """Benchmark de embedding individual para tres longitudes de texto."""
    print("1.  Single Embedding (fallback_embedding)")
    text = "implementar una API REST en Rust con autenticacion JWT" * 5
    cases = [
        ("embedding single (10 chars)", "hi", 200),
        ("embedding single (100 chars)", text[:100], 200),
        ("embedding single (500 chars)", text[:500], 100),
    ]
    for label, sample, n_iter in cases:
        bench(
            label,
            lambda s=sample: fallback_embedding(s),
            lambda s=sample: gpu_embedding(s),
            n_iter=n_iter,
        )


def _bench_batch_embedding() -> None:
    """Benchmark de embedding por lotes para 10, 100 y 1000 mensajes."""
    print("\n2.  Batch Embedding (AgentBus - N messages)")
    texts_10 = [f"mensaje {i}: test de embedding" for i in range(10)]
    texts_100 = [f"mensaje {i}: test de embedding con mas texto" for i in range(100)]
    texts_1000 = [f"mensaje largo {i}: " * 5 for i in range(1000)]
    cases = [
        ("batch 10 messages", texts_10, 100),
        ("batch 100 messages", texts_100, 50),
        ("batch 1000 messages", texts_1000, 10),
    ]
    for label, texts, n_iter in cases:
        bench(
            label,
            lambda t=texts: np.array([fallback_embedding(x) for x in t]),
            lambda t=texts: batch_embed_messages(t),
            n_iter=n_iter,
        )


def _bench_vector_search() -> None:
    """Benchmark de busqueda de similitud coseno en 10k y 100k vectores."""
    print("\n3.  Vector Search (LanceVectorStore)")
    dim = 384
    q = np.random.randn(dim).astype(np.float32)
    db_10k = np.random.randn(10000, dim).astype(np.float32)
    db_100k = np.random.randn(100000, dim).astype(np.float32)
    cases = [
        ("search 10k vectors", db_10k[:100], 50),
        ("search 100k vectors", db_100k[:1000], 20),
    ]
    for label, rows, n_iter in cases:
        bench(
            label,
            lambda r=rows: [
                np.dot(q, v) / (np.linalg.norm(q) * np.linalg.norm(v) + 1e-12)
                for v in r
            ],
            lambda r=rows: gpu_similarity_search(q, r, top_k=5),
            n_iter=n_iter,
        )


def _bench_semantic_cache() -> None:
    """Benchmark del pipeline completo de cache semantica (get + compare)."""
    print("\n4.  Semantic Cache (get + compare)")
    cache_keys = [f"prompt de prueba numero {i}" for i in range(100)]

    def cpu_cache_lookup() -> float:
        query_vec = fallback_embedding("test query")
        best_score = 0.0
        for key in cache_keys:
            kv = fallback_embedding(key)
            score = np.dot(query_vec, kv) / (
                np.linalg.norm(query_vec) * np.linalg.norm(kv) + 1e-12
            )
            best_score = max(best_score, score)
        return best_score

    def gpu_cache_lookup() -> float:
        query_vec = gpu_embedding("test query")
        all_vecs = batch_embed_messages(cache_keys)
        results = gpu_similarity_search(query_vec, all_vecs, top_k=1)
        return results[0][1] if results else 0

    bench("cache lookup 100 entries", cpu_cache_lookup, gpu_cache_lookup, n_iter=30)


def main() -> None:
    """Ejecuta todos los benchmarks y muestra el resumen."""
    print(f"\n{'='*65}")
    print("  Swarmind GPU BENCHMARK")
    print(f"  Device: {DEVICE_NAME} | VRAM: {GPU_MEMORY_GB:.1f}GB | CUDA: {HAVE_CUDA}")
    print(f"{'='*65}\n")
    _bench_single_embedding()
    _bench_batch_embedding()
    _bench_vector_search()
    _bench_semantic_cache()
    print(f"\n{'='*65}")
    print("  BENCHMARK COMPLETE")
    print(f"{'='*65}")


if __name__ == "__main__":
    main()



