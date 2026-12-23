"""Clase principal ``LanceVectorStore``.

Extraido mecanicamente de ``lance_vector_store.py`` (regla AGR < 500 lineas).
La clase conserva la misma API publica y privada; los metodos privados de
backend viven en los mixins de ``backends.py``.

Seleccion de backend (Clean Architecture, ADR-0098): la clase es el adaptador
LanceDB/in-memory. Si el backend efectivo es ``ruscadb``, ``__new__`` devuelve
un :class:`RuscaDBStore` real en lugar de un ``LanceVectorStore`` parcheado con
``setattr``; asi el tipo del objeto refleja la infraestructura que lo respalda
y no hay metodos huerfanos que fallaran sobre ``self._db = None``.
"""
from __future__ import annotations

import logging
import os
from datetime import UTC, datetime
from typing import Any

import numpy as np

# Import del paquete para resolver get_memory_config en runtime: replica el
# global lookup del modulo plano original, de modo que parches de tests como
# ``patch("harness.memory_rag.lance_vector_store.get_memory_config")``
# sigan afectando a __init__() y from_config().
import harness.memory_rag.lance_vector_store as _lance_vector_store

from ..lance_migration import generate_sample_row
from ..memory_config import MemoryBackend, MemoryConfig
from .backends import _LanceDBBackendMixin
from .constants import LANCEDB_ROOT
from .exceptions import VectorStoreError
from .lifecycle import _LifecycleMixin
from .models import _Collection

logger = logging.getLogger("harness.memory_rag.lance_vector_store")

#: Backend por defecto (RuscaDB es la persistencia unica desde el ciclo 11.42).
DEFAULT_BACKEND = "ruscadb"


def _resolve_backend(backend: str | None, config: Any = None) -> str:
    """Resuelve el backend efectivo de memoria.

    Precedencia: argumento explicito > ``VECTOR_BACKEND`` > config > default.

    Args:
        backend: Backend pedido por el llamador.
        config: MemoryConfig opcional con ``vector_backend`` o ``backend``.

    Returns:
        Nombre del backend en minusculas (``ruscadb``/``lancedb``/``memory``).
    """
    if backend is None:
        backend = os.environ.get("VECTOR_BACKEND")
    if backend is None and config is not None:
        candidate = getattr(config, "vector_backend", None)
        if candidate is None:
            candidate = getattr(config, "backend", None)
        backend = getattr(candidate, "value", candidate)
    return str(backend or DEFAULT_BACKEND).lower()


def _load_ruscadb_library() -> bool:
    """Carga la libreria dinamica de RuscaDB; False si no esta disponible.

    Returns:
        True si la libreria cargo, False si fallo (se degrada a LanceDB).
    """
    try:
        from ..ruscadb import load_library

        load_library()
    except (ImportError, OSError) as exc:
        logger.warning("RuscaDB no instalado (%s); backend efectivo = lancedb", exc)
        return False
    return True


class LanceVectorStore(_LanceDBBackendMixin, _LifecycleMixin):
    """
    Unified vector store that wraps LanceDB.

    LanceDB es OBLIGATORIO. Si no esta instalado, se lanza ImportError.
    El fallback in-memory (dict + numpy) solo se activa si allow_fallback=True,
    tipicamente para entornos de test o emergencias controladas.

    Collections are auto-created on first use.
    """

    def __new__(
        cls,
        db_path: str | None = None,
        allow_fallback: bool = False,
        config: MemoryConfig | None = None,
        backend: str | None = None,
    ) -> Any:
        """Devuelve el adaptador del backend efectivo (RuscaDB o LanceDB).

        Args:
            db_path: Ruta de la base; allow_fallback: fallback in-memory.
            config: MemoryConfig opcional; backend: backend pedido.

        Returns:
            Instancia de RuscaDBStore o de LanceVectorStore.
        """
        if cls is not LanceVectorStore or _resolve_backend(backend, config) != "ruscadb":
            return super().__new__(cls)
        if not _load_ruscadb_library():
            return super().__new__(cls)
        try:
            return cls._open_ruscadb(db_path, allow_fallback, config)
        except (ImportError, OSError, RuntimeError) as exc:
            return cls._ruscadb_failed(exc, allow_fallback)

    @staticmethod
    def _open_ruscadb(
        db_path: str | None,
        allow_fallback: bool,
        config: MemoryConfig | None,
    ) -> Any:
        """Construye un RuscaDBStore para el backend efectivo.

        Args:
            db_path: Ruta de la base.
            allow_fallback: Fallback in-memory solicitado.
            config: MemoryConfig opcional.

        Returns:
            Instancia de RuscaDBStore.

        Raises:
            ImportError, OSError, RuntimeError: Si RuscaDB no puede abrirse.
        """
        from ..ruscadb_store import RuscaDBStore

        return RuscaDBStore(db_path=db_path, allow_fallback=allow_fallback, config=config)

    @classmethod
    def _ruscadb_failed(cls, exc: Exception, allow_fallback: bool) -> Any:
        """Decide fallback o error fail-fast tras fallo de RuscaDB.

        Args:
            exc: Excepcion original de RuscaDB.
            allow_fallback: Si True degrada a LanceDB.

        Returns:
            Nueva instancia de LanceVectorStore si hay fallback.

        Raises:
            RuntimeError: Si no se permite fallback.
        """
        if allow_fallback:
            logger.warning("RuscaDB fallo (%s) con allow_fallback=True; backend = lancedb", exc)
            return super().__new__(cls)
        raise RuntimeError(
            "LanceVectorStore | WHAT=adaptador_ruscadb_no_disponible | "
            f"WHY={exc} | WHERE=LanceVectorStore.__new__ | "
            "sugerencia: allow_fallback=True o backend='lancedb'"
        ) from exc

    def __init__(
        self,
        db_path: str | None = None,
        allow_fallback: bool = False,
        config: MemoryConfig | None = None,
        backend: str | None = None,
    ) -> None:
        """Inicializa el vector store con conexion a LanceDB.

        Args:
            db_path: Ruta a la base LanceDB (default: config o memoria central).
            allow_fallback: Permitir fallback a memoria en RAM.
            config: MemoryConfig opcional.
            backend: Backend solicitado.
        """
        resolved, allow_fallback, db_path = self._resolve_init_args(
            db_path, allow_fallback, config, backend,
        )
        self._backend = resolved
        self._rusca = None
        self.db_path = db_path
        self._lancedb_available = False
        self._db: Any = None
        self._mem_collections: dict[str, _Collection] = {}
        self._embedding_dim: int = 384
        self._allow_fallback = allow_fallback
        self._init_storage()

    @staticmethod
    def _resolve_init_args(
        db_path: str | None,
        allow_fallback: bool,
        config: MemoryConfig | None,
        backend: str | None,
    ) -> tuple[str, bool, str | None]:
        """Resuelve backend, fallback y ruta efectiva de inicializacion.

        Args:
            db_path: Ruta explicita de la base.
            allow_fallback: Fallback in-memory solicitado.
            config: MemoryConfig opcional.
            backend: Backend solicitado.

        Returns:
            Tupla ``(backend, allow_fallback, db_path)`` efectiva.
        """
        resolved = _resolve_backend(backend, config)
        if resolved == "ruscadb":
            logger.info("Fallback de backend: ruscadb no disponible, se usa lancedb")
            resolved = "lancedb"
        if resolved == "memory":
            allow_fallback = True
        if config:
            path = db_path or config.lancedb_path
            if not allow_fallback:
                allow_fallback = config.allow_fallback
        else:
            path = db_path or _lance_vector_store.get_memory_config().lancedb_path or LANCEDB_ROOT
        return resolved, allow_fallback, path

    # ------------------------------------------------------------------
    # Initialisation
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Collection management
    # ------------------------------------------------------------------

    def create_collection(
        self,
        name: str,
        schema: dict[str, str] | None = None,
        dim: int | None = None,
    ) -> None:
        """
        Create a new collection.

        Args:
            name: Collection name.
            schema: Optional dict of field_name -> type_string.
            dim: Dimension del embedding para la tabla LanceDB; por defecto
                ``_embedding_dim`` (384). Necesario si el modelo no es 384.
        """
        if self._lancedb_available and self._db is not None:
            self._create_lancedb_collection(name, dim)
            return
        if name in self._mem_collections:
            logger.warning("Collection '%s' already exists; overwriting.", name)
        self._mem_collections[name] = _Collection(
            name=name,
            schema_def=schema or {},
            last_updated=datetime.now(UTC).isoformat(),
        )

    def _create_lancedb_collection(self, name: str, dim: int | None) -> None:
        """Crea la tabla LanceDB con un sample row (schema inferido)."""
        try:
            sample = generate_sample_row(name)
            sample["vector"] = [0.0] * int(dim or self._embedding_dim)
            self._db.create_table(name, data=[sample], mode="overwrite")
            self._db.open_table(name).delete("id = 'init'")
            logger.info("Created LanceDB table '%s' with full schema", name)
        except Exception as exc:
            raise VectorStoreError(
                f"Failed to create LanceDB table '{name}': {exc}"
            ) from exc

    def list_collections(self) -> list[str]:
        """Return list of available collection names."""
        if self._lancedb_available and self._db is not None:
            return list(self._db.list_tables().tables)
        return list(self._mem_collections.keys())

    # ------------------------------------------------------------------
    # Insert
    # ------------------------------------------------------------------

    def insert(
        self,
        collection: str,
        vectors: np.ndarray,
        metadata: list[dict[str, Any]],
    ) -> list[str]:
        """
        Insert vectors with associated metadata into a collection.

        Args:
            collection: Target collection name.
            vectors: Matriz (n_items, dim) o vector unico (lista o ndarray).
            metadata: List of dicts, one per vector.

        Returns:
            List of inserted record IDs.
        """
        array = self._normalized_matrix(vectors)
        if array is None:
            return []
        self._ensure_collection_for(collection, array)
        now = datetime.now(UTC).isoformat()
        if self._lancedb_available and self._db is not None:
            return self._insert_lancedb(collection, array, metadata, now)
        return self._insert_memory(collection, array, metadata, now)

    def _ensure_collection_for(
        self, collection: str, array: np.ndarray
    ) -> None:
        """Crea la coleccion si falta y fija la dimension del embedding."""
        if collection not in self.list_collections():
            # La tabla LanceDB fija la dimension del vector en el schema: se
            # crea con la dimension real del primer insert (no asumir 384).
            self.create_collection(collection, dim=int(array.shape[1]))
        self._embedding_dim = int(array.shape[1])

    @staticmethod
    def _normalized_matrix(vectors: np.ndarray) -> np.ndarray | None:
        """Normaliza la entrada a matriz 2-D float32 (None si esta vacia)."""
        array = np.asarray(vectors, dtype=np.float32)
        if array.ndim == 1:
            array = array.reshape(1, -1)
        return None if array.shape[0] == 0 else array

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update_records(
        self,
        collection: str,
        filters: dict[str, Any],
        updates: dict[str, Any],
    ) -> int:
        """
        Actualiza registros que coinciden con los filtros en una coleccion.

        Args:
            collection: Nombre de la coleccion.
            filters: Dict de campo -> valor para seleccionar registros.
            updates: Dict de campo -> valor con los cambios a aplicar.

        Returns:
            Numero de registros actualizados.
        """
        if self._lancedb_available and self._db is not None:
            return self._update_records_lancedb(collection, filters, updates)
        return self._update_records_memory(collection, filters, updates)

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def search(
        self,
        collection: str,
        query_vector: np.ndarray,
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> list[dict[str, Any]]:
        """
        Vector similarity search with optional metadata filtering.

        Args:
            collection: Collection name.
            query_vector: 1-D query embedding (lista o ndarray).
            top_k: Number of results to return.
            filters: Optional dict of field -> value for pre-filtering.
            **kwargs: Opciones de gobernanza aceptadas por el puerto
                (``allow_quarantined``/``min_trust``/``half_life_days``);
                LanceDB no las aplica (no hay trust tagging nativo).

        Returns:
            List of result dicts with keys: id, score, metadata, created_at.
        """
        array = np.asarray(query_vector, dtype=np.float32).reshape(-1)
        if self._lancedb_available and self._db is not None:
            return self._search_lancedb(collection, array, top_k, filters)

        return self._search_memory(collection, array, top_k, filters)

    # ------------------------------------------------------------------
    # Hybrid search
    # ------------------------------------------------------------------

    def hybrid_search(
        self, collection: str, query_vector: np.ndarray,
        query_text: str = "", top_k: int = 5, **kwargs: Any,
    ) -> list[dict[str, Any]]:
        """Hybrid search: similitud vectorial + re-ranking por keyword.

        Args:
            collection: Collection name.
            query_vector: 1-D query embedding.
            query_text: Keyword string to match against metadata fields.
            top_k: Number of results to return.
            **kwargs: ``keyword_filter`` se acepta como alias historico.

        Returns:
            List of result dicts ordered by combined score.
        """
        alias = kwargs.pop("keyword_filter", None)
        if alias is not None:
            query_text = str(alias)
        vector_results = self.search(collection, query_vector, top_k * 3)
        self._apply_keyword_bonus(vector_results, query_text.lower())
        reranked = sorted(
            vector_results, key=lambda x: x.get("combined_score", 0.0), reverse=True,
        )
        for item in reranked:
            item.pop("_keyword_bonus", None)
        return reranked[:top_k]

    @staticmethod
    def _keyword_bonus(item: dict[str, Any], kw_lower: str) -> float:
        """Puntua 1.0 si la keyword aparece en campos indexables del item.

        Args:
            item: Resultado de busqueda con metadata.
            kw_lower: Keyword en minusculas.

        Returns:
            1.0 si aparece en domain/title/chunk/tags, 0.0 si no.
        """
        meta = item.get("metadata", {})
        fields_to_check = [
            str(meta.get("domain", "")),
            str(meta.get("title", "")),
            str(meta.get("chunk", "")),
            " ".join(meta.get("tags", [])),
        ]
        text = " ".join(fields_to_check).lower()
        return 1.0 if kw_lower in text else 0.0

    def _apply_keyword_bonus(
        self,
        vector_results: list[dict[str, Any]],
        kw_lower: str,
    ) -> None:
        """Anade ``_keyword_bonus`` y ``combined_score`` a cada resultado.

        Args:
            vector_results: Resultados del vector store (mutados in-place).
            kw_lower: Keyword en minusculas.
        """
        for item in vector_results:
            bonus = self._keyword_bonus(item, kw_lower)
            item["_keyword_bonus"] = bonus
            item["combined_score"] = 0.7 * item.get("score", 0.0) + 0.3 * bonus

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------

    def get_collection_stats(self, name: str) -> dict[str, Any]:
        """
        Return collection metadata: item_count, schema, last_updated.

        Args:
            name: Collection name.

        Returns:
            Dict with keys: name, item_count, schema, last_updated.
        """
        if self._lancedb_available and self._db is not None:
            return self._stats_lancedb(name)

        return self._stats_memory(name)

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    @classmethod
    def from_config(cls, config: MemoryConfig | None = None) -> LanceVectorStore:
        """Crea un LanceVectorStore desde un MemoryConfig.

        Args:
            config: MemoryConfig. Si es None, usa get_memory_config().

        Returns:
            LanceVectorStore configurado.
        """
        cfg = config or _lance_vector_store.get_memory_config()
        db_path = cfg.ruscadb_path if cfg.backend == MemoryBackend.RUSCADB else cfg.lancedb_path
        return cls(
            db_path=db_path,
            allow_fallback=cfg.allow_fallback,
            config=cfg,
            backend=cfg.backend.value if hasattr(cfg.backend, "value") else str(cfg.backend),
        )
