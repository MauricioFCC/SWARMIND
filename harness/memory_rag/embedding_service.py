"""
embedding_service.py — Servicio de embeddings con batching inteligente.

Cuando N agentes hacen RAG queries simultaneamente, en lugar de
N llamadas secuenciales (N x 200ms), se batch-ean en UNA sola
llamada (1 x 200ms). Ahorro: 40-60% en latencia de embeddings.

Usa sentence-transformers si esta disponible, con fallback determinista.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

EMBEDDING_DIM = 384
DEFAULT_BATCH_WINDOW_MS = 50  # ventana para acumular requests


# ---------------------------------------------------------------------------
# BatchedEmbeddingService
# ---------------------------------------------------------------------------


class BatchedEmbeddingService:
    """
    Servicio de embeddings con batching temporal.

    Acumula requests de embedding durante una ventana de tiempo,
    luego las procesa en batch (una sola llamada al modelo).

    Uso tipico::

        service = BatchedEmbeddingService()

        # Varios agentes llaman en paralelo:
        vec1 = await service.embed("texto 1")
        vec2 = await service.embed("texto 2")
        # Ambos se procesan en un solo batch

    Si no hay asyncio loop, usar modo sync con embed_sync():

        vec = service.embed_sync("texto")
    """

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        batch_window_ms: int = DEFAULT_BATCH_WINDOW_MS,
        max_batch_size: int = 32,
        device: str = "cpu",
    ):
        self._batch_window = batch_window_ms / 1000  # convertir a segundos
        self._max_batch_size = max_batch_size
        self._model_name = model_name
        self._device = device

        # Estado async
        self._queue: asyncio.Queue = asyncio.Queue()
        self._pending: dict[str, asyncio.Future] = {}
        self._running = False

        # Modelo (lazy init)
        self._model: Any = None
        self._model_available = False
        self._sync_lock = False

        # Stats
        self._stats: dict[str, Any] = {
            "total_requests": 0,
            "batches": 0,
            "avg_batch_size": 0.0,
            "errors": 0,
            "total_time_ms": 0,
        }

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def embed(self, text: str) -> np.ndarray:
        """
        Embed un texto (async con batching).

        Si el event loop no esta corriendo, usa embed_sync().
        """
        self._stats["total_requests"] += 1

        # Intentar modo async
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            # No hay event loop, usar sync
            return self.embed_sync(text)

        # Iniciar background task si no esta corriendo
        if not self._running:
            self._running = True
            asyncio.ensure_future(self._batch_loop(), loop=loop)

        # Encolar y esperar
        future = loop.create_future()
        key = uuid.uuid4().hex
        self._pending[key] = future
        await self._queue.put((key, text))

        return await future

    def embed_sync(self, text: str) -> np.ndarray:
        """
        Embed un texto en modo sync (sin batching).

        Util cuando no hay event loop (tests, scripts one-shot).
        """
        self._stats["total_requests"] += 1
        self._ensure_model()

        if self._model_available and self._model is not None:
            try:
                emb = self._model.encode(text, normalize_embeddings=True)
                return np.array(emb, dtype=np.float32)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Model embedding failed: %s", exc)
                self._stats["errors"] += 1

        return self._fallback_embedding(text)

    def embed_batch_sync(self, texts: list[str]) -> np.ndarray:
        """
        Embed una lista de textos en batch (modo sync).

        Returns: array (n, dim)
        """
        if not texts:
            return np.zeros((0, EMBEDDING_DIM), dtype=np.float32)

        self._ensure_model()

        if self._model_available and self._model is not None and len(texts) > 1:
            try:
                embs = self._model.encode(texts, normalize_embeddings=True)
                return np.array(embs, dtype=np.float32)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Batch embedding failed: %s", exc)
                self._stats["errors"] += 1

        # Fallback: uno por uno
        return np.array([self._fallback_embedding(t) for t in texts], dtype=np.float32)

    def get_stats(self) -> dict[str, Any]:
        """Return service statistics."""
        stats = dict(self._stats)
        if stats["batches"] > 0:
            stats["avg_batch_size"] = round(
                stats["total_requests"] / stats["batches"], 1
            )
        stats["model_available"] = self._model_available
        stats["model"] = self._model_name
        return stats

    def stop(self) -> None:
        """Detiene el loop de batching y cancela los futuros pendientes.

        El ``_batch_loop`` sale en la siguiente iteracion (como maximo tras
        ``2 * batch_window``); los requests en vuelo se cancelan para que no
        queden esperando una respuesta que ya no llegara.
        """
        self._running = False
        for future in self._pending.values():
            if not future.done():
                future.cancel()
        self._pending.clear()

    # ------------------------------------------------------------------
    # Internal: Async batching
    # ------------------------------------------------------------------

    async def _batch_loop(self) -> None:
        """Background loop: acumula requests, batch-ea, resuelve futures."""
        while self._running:
            batch: list[tuple[str, str]] = []
            first = await self._get_first_batch_item()
            if first is None:
                continue
            batch.append(first)
            deadline = time.monotonic() + self._batch_window
            await self._fill_batch(batch, deadline)
            if not batch:
                continue
            self._process_batch(batch)

    async def _get_first_batch_item(self) -> tuple[str, str] | None:
        """Espera el primer item del batch; None si hubo timeout o error.

        Returns:
            Tupla (key, texto) o None para reintentar la espera.
        """
        try:
            key, text = await asyncio.wait_for(
                self._queue.get(), timeout=self._batch_window * 2
            )
            return key, text
        except TimeoutError as exc:
            logger.debug(
                "embedding_service: WHAT=timeout esperando request; WHY=%s; "
                "WHERE=_batch_loop",
                exc,
            )
            return None
        except Exception as _exc:  # noqa: BLE001
            logger.warning("embedding_service: %s", _exc)
            return None

    async def _fill_batch(self, batch: list[tuple[str, str]], deadline: float) -> None:
        """Acumula items adicionales durante la ventana del batch.

        Args:
            batch: Lista mutable de items ya acumulados.
            deadline: Instante monotonic de cierre de la ventana.
        """
        while time.monotonic() < deadline and len(batch) < self._max_batch_size:
            try:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                key, text = await asyncio.wait_for(self._queue.get(), timeout=remaining)
                batch.append((key, text))
            except (TimeoutError, asyncio.CancelledError) as exc:
                logger.debug(
                    "embedding_service: WHAT=ventana de batch cerrada; WHY=%s; "
                    "WHERE=_batch_loop",
                    exc,
                )
                break
            except Exception as _exc:  # noqa: BLE001
                logger.warning("embedding_service: %s", _exc)
                continue

    def _process_batch(self, batch: list[tuple[str, str]]) -> None:
        """Procesa un batch: embeddings, resolucion de futures y stats.

        Args:
            batch: Items (key, texto) acumulados en la ventana.
        """
        self._stats["batches"] += 1
        start = time.perf_counter()
        try:
            texts = [t for _, t in batch]
            embeddings = self.embed_batch_sync(texts)
            for (key, _), emb in zip(batch, embeddings):
                self._resolve_pending(key, result=emb)
            elapsed = (time.perf_counter() - start) * 1000
            self._stats["total_time_ms"] += elapsed
            logger.debug(
                "Batch %d: %d texts in %.1fms",
                self._stats["batches"], len(batch), elapsed,
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("Batch processing failed: %s", exc)
            self._stats["errors"] += len(batch)
            for key, _ in batch:
                self._resolve_pending(key, error=exc)

    def _resolve_pending(
        self, key: str, result: Any = None, error: BaseException | None = None
    ) -> None:
        """Resuelve con resultado o excepcion el future pendiente de un item.

        Args:
            key: Clave del request pendiente.
            result: Resultado a asignar cuando no hay error.
            error: Excepcion a propagar, si existe.
        """
        future = self._pending.pop(key, None)
        if future is None or future.done():
            return
        if error is not None:
            future.set_exception(error)
        else:
            future.set_result(result)

    # ------------------------------------------------------------------
    # Internal: Model management
    # ------------------------------------------------------------------

    def _ensure_model(self) -> None:
        """Lazy-init del modelo sentence-transformers."""
        if self._model_available or self._sync_lock:
            return

        self._sync_lock = True
        try:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(
                self._model_name,
                device=self._device,
            )
            self._model_available = True
            logger.info(
                "Embedding model loaded: %s (device=%s)",
                self._model_name, self._device,
            )
        except ImportError:
            logger.warning(
                "sentence-transformers not installed. Using fallback embedding. "
                "Install: pip install sentence-transformers"
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Failed to load model %s: %s. Using fallback.",
                self._model_name, exc,
            )
        finally:
            self._sync_lock = False

    @staticmethod
    def _fallback_embedding(text: str) -> np.ndarray:
        """Deterministic fallback (no model required)."""
        dim = EMBEDDING_DIM
        vec = np.zeros(dim, dtype=np.float32)
        for i, ch in enumerate(text.encode("utf-8", errors="replace")):
            idx = (i * 7 + ch) % dim
            vec[idx] += 1.0
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec /= norm
        return vec
