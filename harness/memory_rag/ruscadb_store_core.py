"""Inicializacion y catalogo de RuscaDBStore (mixin SP-18)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, cast

from harness.observability.latency import LatencyWindow

from .ruscadb import RuscadbError, capabilities, create_table, execute
from .ruscadb import open_with_options as rdb_open_opts
from .ruscadb_store_shared import (
    _DEFAULT_COLLECTIONS,
    _GOVERNANCE_COLUMNS,
    _LATENCY_OPS,
    _OPEN_LOCK,
    _SCHEMA,
    _resolve_ffi,
    _safe_ident,
    logger,
)

#: Reconciliacion periodica (SSGM) activa por defecto cada N escrituras.
DEFAULT_RECONCILE_EVERY = 500

#: Valores de entorno que desactivan un mecanismo activo por defecto.
_DISABLED_VALUES = frozenset({"0", "false", "off", "no", "disabled"})


class _CoreMixin:
    """Inicializacion y catalogo de RuscaDBStore (mixin SP-18)."""

    _handle: Any
    _allow_fallback: Any
    _caps: Any
    _collections: Any
    _text_columns: Any
    _embedding_dim: Any
    _blob_path: Any
    _readonly: Any
    _memory_guard: Any
    _strict_guard: Any
    _heat_policy: Any
    _reconcile_every: Any
    _reconcile_counter: Any
    _index_governance: Any
    _oversample_tuner: Any
    _calibrate_bq: Any
    _calibration_rate: Any
    _binary_queries: Any
    _binary_calibrations: Any
    _legacy_tables: Any
    _governance_ready: Any
    _pool_capacity: Any
    _query_cache: Any
    _query_cache_enabled: Any
    _latency_windows: Any
    _cache_hits: Any
    _cache_misses: Any
    _cache_expired: Any
    _cache_sets: Any
    db_path: Any

    def __init__(
        self, db_path: str | None = None, allow_fallback: bool = False, config: Any = None,
        blob_path: str | None = None, readonly: bool = False, memory_guard: Any = None,
        strict_guard: bool | None = None, heat_policy: Any = None, reconcile_every: int | None = None,
        index_governance: bool | None = None, oversample_tuner: Any = None, calibrate_bq: bool | None = None,
        pool_capacity: int | None = None) -> None:
        """Abre la base y garantiza las colecciones base.
        Args:
            db_path: Ruta de la base; por defecto ``config.ruscadb_path``.
            allow_fallback: Compatibilidad con la firma de LanceVectorStore.
            config: MemoryConfig opcional con ``ruscadb_path``.
            blob_path: Directorio del blob store; por defecto ``<db>.blobs``.
            readonly: Abre en modo solo lectura (lectores concurrentes).
            memory_guard: Guard de escritura opcional (``MemoryGuard``); si no
                se inyecta, se toma el opt-in de ``SWARMIND_MEMORY_GUARD``.
            strict_guard: Si True un fallo del guard lanza ``ValueError``.
            heat_policy: ``HeatPolicy`` opcional de decaimiento por coleccion.
            reconcile_every: Cada cuantas escrituras se reconcilia (SSGM).
            index_governance: Crea indices en ``trust_tier``/``session_id``.
            oversample_tuner: ``OversampleTuner`` opcional para el KNN binario.
            calibrate_bq: Muestrea recalls y ajusta el oversample.
            pool_capacity: Marcos del buffer pool (>= 1); default 64.
        """
        resolved = self._resolve_db_path(db_path, config)
        self._init_paths(resolved, allow_fallback, blob_path, readonly)
        self._init_governance(memory_guard, strict_guard, heat_policy, reconcile_every, index_governance)
        self._init_tuning(oversample_tuner, calibrate_bq)
        self._init_pool(pool_capacity, config)
        self._init_telemetry()
        self._open_handle()

    @classmethod
    def _resolve_db_path(cls, db_path: str | None, config: Any) -> str:
        """Resuelve la ruta efectiva de la base (explicita, config o legado).

        Args:
            db_path: Ruta explicita; None delega en la configuracion.
            config: ``MemoryConfig`` opcional con ``ruscadb_path``.

        Returns:
            Ruta del archivo de la base.
        """
        if db_path is None and config is None:
            try:
                from .memory_config import get_memory_config

                config = get_memory_config()
            except Exception:  # noqa: BLE001 - sin config se usa el legado
                config = None
        resolved = db_path or (getattr(config, "ruscadb_path", "") if config else "")
        if resolved:
            return str(resolved)
        return cls._legacy_db_path(db_path)

    @staticmethod
    def _legacy_db_path(db_path: str | None) -> str:
        """Ruta repo-local de respaldo (tests/CI no tocan la DB personal).

        Args:
            db_path: Ruta explicita pedida (None en tests).

        Returns:
            Ruta del ``ruscadb.db`` repo-local (o ``db/test`` bajo pytest).
        """
        base_dir = Path(__file__).resolve().parent.parent / "db"
        if os.environ.get("PYTEST_CURRENT_TEST") and not db_path:
            base_dir = base_dir / "test"
        base_dir.mkdir(parents=True, exist_ok=True)
        return str(base_dir / "ruscadb.db")

    def _init_paths(
        self,
        db_path: str,
        allow_fallback: bool,
        blob_path: str | None,
        readonly: bool,
    ) -> None:
        """Inicializa rutas, capacidades y banderas base.

        Args:
            db_path: Ruta resuelta de la base.
            allow_fallback: Permite degradar de backend.
            blob_path: Directorio de blobs (None = hermano de la base).
            readonly: Modo solo lectura.
        """
        self.db_path = db_path
        self._allow_fallback = allow_fallback
        self._caps = capabilities()
        self._collections: set[str] = set()
        self._text_columns: dict[str, str] = {}
        self._embedding_dim: int = 384
        self._blob_path = blob_path or self._default_blob_path(db_path)
        self._readonly = readonly

    def _init_governance(
        self,
        memory_guard: Any,
        strict_guard: bool | None,
        heat_policy: Any,
        reconcile_every: int | None,
        index_governance: bool | None,
    ) -> None:
        """Inicializa guard, heat y reconciliacion con defaults seguros medidos.

        Guard, heat y reconciliacion quedan activos por defecto; se desactivan
        con ``SWARMIND_MEMORY_GUARD=0``, ``SWARMIND_MEMORY_HEAT=0`` y
        ``SWARMIND_RECONCILE_EVERY=0``.
        """
        if memory_guard is None:
            from .memory_guard import guard_from_env

            memory_guard = guard_from_env()
        self._memory_guard = memory_guard
        if strict_guard is None:
            strict_guard = os.environ.get("SWARMIND_MEMORY_GUARD_STRICT", "") == "1"
        self._strict_guard = bool(strict_guard)
        self._heat_policy = self._resolve_heat_policy(heat_policy)
        self._reconcile_every = self._resolve_reconcile_every(reconcile_every)
        self._reconcile_counter = 0
        if index_governance is None:
            index_governance = os.environ.get("SWARMIND_INDEX_GOVERNANCE", "") == "1"
        self._index_governance = bool(index_governance)

    @staticmethod
    def _resolve_heat_policy(heat_policy: Any) -> Any:
        """HeatPolicy inyectada o default activo salvo ``SWARMIND_MEMORY_HEAT=0``."""
        if heat_policy is not None:
            return heat_policy
        flag = os.environ.get("SWARMIND_MEMORY_HEAT", "1").strip().lower()
        if flag in _DISABLED_VALUES:
            return None
        from .memory_heat import HeatPolicy

        return HeatPolicy()

    @staticmethod
    def _resolve_reconcile_every(reconcile_every: int | None) -> int:
        """Periodo de reconciliacion inyectado o default activo (env 0 desactiva)."""
        if reconcile_every is not None:
            return max(int(reconcile_every), 0)
        raw = os.environ.get("SWARMIND_RECONCILE_EVERY")
        value = DEFAULT_RECONCILE_EVERY if raw is None or raw == "" else int(raw or 0)
        return max(int(value), 0)

    def _init_tuning(self, oversample_tuner: Any, calibrate_bq: bool | None) -> None:
        """Inicializa el KNN binario y su calibracion por muestreo."""
        if oversample_tuner is None:
            from .binary_tuning import OversampleTuner

            target = float(os.environ.get("SWARMIND_BQ_TARGET_RECALL", "0.90") or 0.90)
            oversample_tuner = OversampleTuner(target_recall=target, store=self)
        self._oversample_tuner = oversample_tuner
        if calibrate_bq is None:
            calibrate_bq = os.environ.get("SWARMIND_BQ_CALIBRATE", "") == "1"
        self._calibrate_bq = bool(calibrate_bq)
        self._calibration_rate = float(os.environ.get("SWARMIND_BQ_SAMPLE_RATE", "0.05") or 0.05)
        self._binary_queries = 0
        self._binary_calibrations = 0
        #: Tablas creadas con el esquema legacy (sin columnas de gobernanza).
        self._legacy_tables: set[str] = set()
        #: Tablas ya migradas/verificadas con columnas de gobernanza.
        self._governance_ready: set[str] = set()

    def _init_pool(self, pool_capacity: int | None, config: Any) -> None:
        """Resuelve el tamano del buffer pool (>= 1 marco).

        Raises:
            ValueError: Si el tamano resuelto es menor que 1.
        """
        if pool_capacity is None:
            pool_capacity = getattr(config, "ruscadb_pool_capacity", None)
        if pool_capacity is None:
            pool_capacity = int(os.environ.get("RUSCADB_POOL_CAPACITY", "64") or 64)
        pool_capacity = int(pool_capacity)
        if pool_capacity < 1:
            raise ValueError(
                f"WHAT: pool_capacity invalido: {pool_capacity}"
                f"WHY: el buffer pool necesita al menos un marco"
                f"WHERE: RuscaDBStore.__init__()"
            )
        self._pool_capacity = pool_capacity

    def _init_telemetry(self) -> None:
        """Inicializa cache de consultas, latencias y metricas del cache semantico."""
        from .query_cache import QueryResultCache

        self._query_cache = QueryResultCache(ttl_sec=300.0)
        self._query_cache_enabled = True
        self._latency_windows: dict[str, LatencyWindow] = {op: LatencyWindow() for op in _LATENCY_OPS}
        self._cache_hits = 0
        self._cache_misses = 0
        self._cache_expired = 0
        self._cache_sets = 0

    def _open_handle(self) -> None:
        """Abre el handle nativo y garantiza las colecciones base."""
        with _OPEN_LOCK:
            self._handle = rdb_open_opts(
                self.db_path,
                pool_capacity=self._pool_capacity,
                blob_path=None if self._readonly else self._blob_path,
                readonly=self._readonly,
            )
        if not self._readonly:
            self._ensure_collections()

    @staticmethod
    def _default_blob_path(db_path: str) -> str:
        """Deriva el directorio de blobs hermano de la base.

        Args:
            db_path: Ruta del archivo de la base.

        Returns:
            Ruta ``<stem>.blobs`` junto a la base.
        """
        path = Path(db_path)
        return str(path.parent / f"{path.stem}.blobs")

    # ------------------------------------------------------------------
    # Catalog
    # ------------------------------------------------------------------

    def list_collections(self, refresh: bool = False) -> list[str]:
        """Lista las colecciones visibles (excluye tablas internas ``_*``).

        Args:
            refresh: Si True fuerza una consulta FFI ``list_tables``; si False
                y la cache ya esta poblada, devuelve la cache (O(1)).

        Returns:
            Nombres de colecciones ordenados.
        """
        if self._collections and not refresh:
            return sorted(self._collections)
        try:
            names = _resolve_ffi("list_tables")(self._handle)
            if names:
                self._collections = {name for name in names if not name.startswith("_")}
                return sorted(self._collections)
        except RuscadbError as exc:
            logger.debug("list_tables fallo: %s", exc)
        return sorted(self._collections)

    def create_collection(self, name: str, schema: Any = None) -> None:
        """Crea una coleccion con el esquema base e indices secundarios.

        Args:
            name: Nombre de la coleccion (identificador RQL valido).
            schema: Ignorado; se conserva por compatibilidad de firma.
        """
        _safe_ident(name)
        if name in self.list_collections():
            self._collections.add(name)
            return
        try:
            create_table(self._handle, name, list(_SCHEMA))
            self._index(name, "id")
            self._index(name, "created_at")
            if self._index_governance:
                for column in _GOVERNANCE_COLUMNS:
                    self._index(name, column)
        except RuscadbError as exc:
            logger.debug("create_collection '%s' fallo: %s", name, exc)
        self._collections.add(name)

    def _index(self, collection: str, column: str) -> None:
        """Crea un indice secundario si la DLL lo soporta (best-effort).

        Args:
            collection: Tabla destino.
            column: Columna a indexar.
        """
        if not self._caps.get("ruscadb_create_index"):
            return
        try:
            _resolve_ffi("create_index")(self._handle, collection, column)
        except RuscadbError as exc:
            logger.debug("indice %s.%s no creado: %s", collection, column, exc)

    def _ensure_collections(self) -> None:
        """Crea las colecciones base y la tabla interna de mapeo (idempotente)."""
        existing = set(_resolve_ffi("list_tables")(self._handle))
        self._collections = {name for name in existing if not name.startswith("_")}
        if "_rid_map" not in existing:
            try:
                create_table(
                    self._handle,
                    "_rid_map",
                    [
                        {"name": "id", "type": "Text"},
                        {"name": "collection", "type": "Text"},
                        {"name": "rid", "type": "Text"},
                    ],
                )
                self._index("_rid_map", "id")
            except RuscadbError as exc:
                logger.debug("_rid_map no creada: %s", exc)
        visible = set(self.list_collections())
        for name in _DEFAULT_COLLECTIONS:
            if name in visible:
                continue
            self.create_collection(name)

    def _text_column(self, collection: str) -> str:
        """Detecta la columna FTS disponible (``text`` o ``metadata``).

        Las bases creadas antes del esquema con ``text`` no tienen esa columna;
        en ese caso se usa ``metadata`` para no romper la busqueda.

        Args:
            collection: Tabla a inspeccionar.

        Returns:
            Nombre de la columna indexable con ``MATCH``.
        """
        if collection in self._text_columns:
            return cast(str, self._text_columns[collection])
        column = "metadata"
        try:
            execute(self._handle, f"SELECT text FROM {_safe_ident(collection)} LIMIT 1")  # nosec B608
            column = "text"
        except RuscadbError:
            column = "metadata"
        self._text_columns[collection] = column
        return column
