"""
Cognition store synchronisation.

Manages the ``asi_cognition_store`` collection — a persistent knowledge base
of lessons, insights, and cognition artefacts produced by the evolve loop.
"""
from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import numpy as np

from harness.common import fallback_embedding
from harness.memory_rag.lance_vector_store import LanceVectorStore

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_COGNITION_COLLECTION = "asi_cognition_store"
_EMBEDDING_DIM = 384
# Limite de escaneo para verificaciones de existencia por id (``has_lesson``).
# WHY: ``get_lesson_by_id`` limita a ``top_k=1`` ANTES de filtrar, por lo que en
# colecciones densas puede no encontrar el id; escanear amplio antes de filtrar
# hace fiable la comprobacion de existencia (LanceDB y store en memoria).
_HAS_LESSON_SCAN_LIMIT = 10_000


# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------


@dataclass
class CognitionLesson:
    """A single cognition artefact / lesson stored in the collection."""

    id: str
    title: str
    content: str
    domain: str
    tags: list[str] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)
    created_at: str = ""
    access_count: int = 0
    last_accessed: str = ""

    def to_dict(self) -> dict[str, Any]:
        """To dict."""
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "domain": self.domain,
            "tags": self.tags,
            "metrics": self.metrics,
            "created_at": self.created_at,
            "access_count": self.access_count,
            "last_accessed": self.last_accessed,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CognitionLesson:
        """From dict."""
        return cls(
            id=data.get("id", ""),
            title=data.get("title", ""),
            content=data.get("content", ""),
            domain=data.get("domain", ""),
            tags=data.get("tags", []),
            metrics=data.get("metrics", {}),
            created_at=data.get("created_at", ""),
            access_count=data.get("access_count", 0),
            last_accessed=data.get("last_accessed", ""),
        )


# ---------------------------------------------------------------------------
# CognitionSync
# ---------------------------------------------------------------------------


class CognitionSync:
    """
    Synchronises cognition artefacts with the vector store.

    Provides CRUD-style operations on the ``asi_cognition_store`` collection,
    with automatic vector embedding and search.
    """

    def __init__(
        self,
        vector_store: LanceVectorStore | None = None,
        embedding_fn: callable | None = None,
    ) -> None:
        """
        Args:
            vector_store: A ``LanceVectorStore`` instance.  Defaults to a new one.
            embedding_fn: Optional text -> np.ndarray embedding function.
        """
        self.store = vector_store or LanceVectorStore()
        self._embedding_fn = embedding_fn or self._default_embedding

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def add_lesson(
        self,
        title: str,
        content: str,
        domain: str,
        tags: list[str] | None = None,
        metrics: dict[str, Any] | None = None,
        *,
        lesson_id: str | None = None,
    ) -> CognitionLesson:
        """
        Create a new cognition lesson and persist it to the store.

        Args:
            title: Short title for the lesson.
            content: Full lesson text / insight.
            domain: Knowledge domain (e.g. ``"trading"``, ``"ml"``, ``"infra"``).
            tags: Optional list of tags for filtering.
            metrics: Optional dict of numeric or categorical metrics.
            lesson_id: Id deterministico opcional (KW-only). Si es ``None`` se
                genera un UUID. Se usa para siembras idempotentes (p. ej.
                ``CognitionSeeder``), donde el mismo origen debe producir el
                mismo id para deduplicar.

        Returns:
            The newly created ``CognitionLesson``.
        """
        return self._create_and_persist(
            title, content, domain, tags, metrics, lesson_id)

    def _create_and_persist(
        self, title: str, content: str, domain: str, tags: list[str] | None,
        metrics: dict[str, Any] | None, lesson_id: str | None,
    ) -> CognitionLesson:
        """Construye la leccion, la embebe y la persiste en el store.

        Args:
            title: Titulo corto de la leccion.
            content: Texto completo de la leccion.
            domain: Dominio de conocimiento.
            tags: Tags opcionales de filtrado.
            metrics: Metricas opcionales.
            lesson_id: Id deterministico opcional.

        Returns:
            La ``CognitionLesson`` creada.
        """
        lesson = CognitionLesson(
            id=lesson_id or str(uuid.uuid4()),
            title=title, content=content, domain=domain,
            tags=tags or [], metrics=metrics or {},
            created_at=datetime.now(UTC).isoformat(),
            access_count=0, last_accessed="",
        )
        text_for_embedding = f"{title} {content}"
        vector = self._embedding_fn(text_for_embedding).reshape(1, -1)
        self._store_lesson(lesson, vector, lesson.to_dict())
        return lesson

    def _store_lesson(
        self, lesson: CognitionLesson, vector: Any, metadata: dict[str, Any]
    ) -> None:
        """Inserta la leccion en el vector store (best-effort, logueado).

        Args:
            lesson: Leccion a persistir.
            vector: Embedding con forma ``(1, dim)``.
            metadata: Metadatos asociados a la leccion.
        """
        try:
            self.store.insert(_COGNITION_COLLECTION, vector, [metadata])
            logger.info(
                "Lesson added — id=%s domain=%s title=%s",
                lesson.id, lesson.domain, lesson.title,
            )
        except Exception:
            logger.exception("Failed to persist lesson to vector store.")

    def search_lessons(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[CognitionLesson]:
        """
        Search cognition lessons by semantic similarity.

        Args:
            query: Natural language query string.
            top_k: Maximum number of results to return.

        Returns:
            List of ``CognitionLesson`` instances ordered by relevance.
        """
        query_vec = self._embedding_fn(query)
        try:
            results = self.store.search(
                _COGNITION_COLLECTION, query_vec, top_k=top_k
            )
        except Exception:
            logger.exception("Cognition lesson search failed.")
            return []
        lessons = [CognitionLesson.from_dict(r.get("metadata", {})) for r in results]
        for lesson in lessons:
            self._bump_access(lesson)
        return lessons

    def get_lesson_by_id(self, lesson_id: str) -> CognitionLesson | None:
        """
        Retrieve a single cognition lesson by its ID.

        Args:
            lesson_id: The UUID of the lesson.

        Returns:
            The ``CognitionLesson`` or ``None`` if not found.
        """
        try:
            # Use a dummy vector and rely on metadata filter
            dummy = np.zeros(_EMBEDDING_DIM, dtype=np.float32)
            results = self.store.search(
                _COGNITION_COLLECTION,
                dummy,
                top_k=1,
                filters={"id": lesson_id},
            )
        except Exception:
            logger.exception("Failed to retrieve lesson %s", lesson_id)
            return None

        if not results:
            return None

        meta = results[0].get("metadata", {})
        lesson = CognitionLesson.from_dict(meta)
        self._bump_access(lesson)
        return lesson

    def has_lesson(self, lesson_id: str) -> bool:
        """
        Indica si existe una leccion con ``lesson_id`` (metodo aditivo).

        WHAT: comprobacion booleana de existencia por id. WHY: ``get_lesson_by_id``
        limita a ``top_k=1`` antes de filtrar, lo que puede dar falsos negativos
        en colecciones densas; aqui se escanea con ``_HAS_LESSON_SCAN_LIMIT``
        antes de filtrar. WHERE: dedup idempotente del ``CognitionSeeder``.

        Args:
            lesson_id: Identificador de la leccion (p. ej. ``"adr-0092"``).

        Returns:
            ``True`` si existe; ``False`` si no existe, si el id es vacio, o si
            el store falla (best-effort, logueado).
        """
        if not lesson_id:
            return False
        try:
            results = self._search_with_dummy({"id": lesson_id}, _HAS_LESSON_SCAN_LIMIT)
        except Exception:
            logger.exception(
                "has_lesson: fallo al consultar la leccion '%s' "
                "(WHAT=store.search lanzo; WHY=store no disponible/corrupto; "
                "WHERE=CognitionSync.has_lesson)",
                lesson_id,
            )
            return False
        return bool(results)

    def _search_with_dummy(
        self, filters: dict[str, Any], top_k: int
    ) -> list[dict[str, Any]]:
        """Busca en la coleccion de cognition con un vector dummy.

        Args:
            filters: Filtros de metadata aplicados en la busqueda.
            top_k: Numero maximo de resultados.

        Returns:
            Resultados crudos del vector store.
        """
        dummy = np.zeros(_EMBEDDING_DIM, dtype=np.float32)
        return self.store.search(
            _COGNITION_COLLECTION, dummy, top_k=top_k, filters=filters
        )

    @staticmethod
    def _lessons_from_results(
        results: list[dict[str, Any]],
    ) -> list[CognitionLesson]:
        """Convierte resultados crudos del store en ``CognitionLesson``.

        Args:
            results: Resultados crudos del vector store.

        Returns:
            Lista de lecciones construidas desde metadata.
        """
        return [CognitionLesson.from_dict(r.get("metadata", {})) for r in results]

    def get_lessons_by_domain(
        self, domain: str, top_k: int = 20
    ) -> list[CognitionLesson]:
        """
        Retrieve all lessons belonging to a given domain.

        Args:
            domain: Domain string to filter by.
            top_k: Maximum results.

        Returns:
            List of ``CognitionLesson`` instances.
        """
        try:
            results = self._search_with_dummy({"domain": domain}, top_k)
        except Exception:
            logger.exception(
                "Failed to retrieve lessons for domain '%s'", domain
            )
            return []
        return self._lessons_from_results(results)

    def get_all_tags(self) -> list[str]:
        """
        Return a flat list of all unique tags across stored lessons.
        """
        try:
            dummy = np.zeros(_EMBEDDING_DIM, dtype=np.float32)
            # Request a large batch to get a representative tag set
            results = self.store.search(
                _COGNITION_COLLECTION, dummy, top_k=100
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("cognition_sync: search de tags fallo, retorno vacio: %s", exc)
            return []

        seen: set = set()
        for r in results:
            tags = r.get("metadata", {}).get("tags", [])
            seen.update(tags)
        return sorted(seen)

    def delete_lesson(self, lesson_id: str) -> bool:
        """Elimina una leccion por ID.

        Comprueba existencia primero (``has_lesson``) para devolver un booleano
        fiable y despues delega en ``delete`` del store (puerto
        ``VectorStorePort``).

        Args:
            lesson_id: Id de la leccion a eliminar.

        Returns:
            ``True`` si existia y se elimino; ``False`` si no existia o fallo.
        """
        if not self.has_lesson(lesson_id):
            logger.info("delete_lesson: %s no existe (no-op)", lesson_id)
            return False
        try:
            removed = self.store.delete(_COGNITION_COLLECTION, [lesson_id])
        except Exception:
            logger.exception("delete_lesson fallo al borrar id=%s", lesson_id)
            return False
        logger.info("Lesson deleted - id=%s removed=%s", lesson_id, removed)
        return True

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _bump_access(self, lesson: CognitionLesson) -> None:
        """Incrementa ``access_count`` y ``last_accessed`` (best-effort).

        Args:
            lesson: Leccion recuperada del store.
        """
        updates = {
            "access_count": int(lesson.access_count) + 1,
            "last_accessed": datetime.now(UTC).isoformat(),
        }
        try:
            self.store.update_records(
                _COGNITION_COLLECTION, {"id": lesson.id}, updates
            )
        except Exception:
            logger.debug(
                "No se pudo actualizar access_count de %s", lesson.id, exc_info=True
            )

    @staticmethod
    def _default_embedding(text: str) -> np.ndarray:
        """Fallback embedding: delega en ``harness.common.fallback_embedding``.

        Args:
            text: Texto a embedder.

        Returns:
            Vector normalizado de dimension 384 (``_EMBEDDING_DIM``).
        """
        return fallback_embedding(text, dim=_EMBEDDING_DIM)
