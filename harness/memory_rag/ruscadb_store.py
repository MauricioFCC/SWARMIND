"""Adaptador RuscaDB: usa el potencial completo del motor (multi-modelo).

Cubre las capacidades del motor expuestas por el C-ABI extendido:

- relacional: escalares tipados, indices secundarios (``create_index``);
- documental: metadata JSON persistida y consultable;
- vectorial: KNN/HNSW sobre embeddings ``float32``;
- texto: FTS BM25 (``MATCH``) con columna ``text``;
- grafo: aristas tipadas + ``TRAVERSE edges DEPTH n``;
- multimodal: blob store content-addressed (``put_blob``/``get_blob``);
- MVCC: update/delete por ``RecordId`` con visibilidad por snapshot;
- operacional: ``integrity_check``, backup online, ``explain`` y ``last_lsn``.

Degrada con elegancia si la DLL cargada no exporta las funciones extendidas:
en ese caso usa solo el subconjunto disponible.
"""

from __future__ import annotations

import datetime as _dt
import json
import logging
import math
import os
import re
import threading
import time

_OPEN_LOCK = threading.RLock()
import uuid
from pathlib import Path
from typing import Any

import numpy as np

from harness.observability.latency import LatencyWindow

from .ruscadb import (
    RC_DOMAIN_ERROR,
    RuscadbError,
    alter_table_add_column,
    capabilities,
    close,
    commit,
    create_index,
    create_table,
    delete_record,
    execute,
    explain,
    gc_blobs,
    get_blob,
    get_record,
    insert_record,
    integrity_check,
    last_inserted_id,
    last_lsn,
    list_tables,
    put_blob,
    search_bq,
    search_filtered,
    search_quantized,
    update_record,
)
from .ruscadb import (
    backup as rdb_backup,
)
from .ruscadb import (
    open_with_options as rdb_open_opts,
)

logger = logging.getLogger("harness.memory_rag.ruscadb_store")

#: Colecciones creadas en el primer arranque.
_DEFAULT_COLLECTIONS = ("memory", "semantic_cache", "agent_workspace_logs")

#: Esquema base de una coleccion (``text`` es la columna FTS BM25).
#: Las columnas de gobernanza son de primera clase (indexables) para que el
#: retrieval no dependa de parsear JSON; las tablas legacy no las tienen y el
#: insert degrada a metadata (ver ``_insert_row``).
_SCHEMA = (
    {"name": "id", "type": "Text"},
    {"name": "text", "type": "Text"},
    {"name": "metadata", "type": "Text"},
    {"name": "created_at", "type": "Text"},
    {"name": "source", "type": "Text"},
    {"name": "trust_tier", "type": "Text"},
    {"name": "session_id", "type": "Text"},
    {"name": "derived_from", "type": "Text"},
    {"name": "write_gate_verdict", "type": "Text"},
)

#: Columnas de gobernanza que se indexan si el motor lo soporta.
_GOVERNANCE_COLUMNS = ("trust_tier", "session_id")

#: Identificadores RQL seguros (evita inyeccion por nombre de coleccion/columna).
_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

#: Constante de Reciprocal Rank Fusion (Cormack et al., 2009).
_RRF_K = 60

#: Opciones de serializacion compacta de metadata (sin espacios): menos bytes
#: por fila sin cambiar el contenido logico del documento JSON.
_JSON_COMPACT: dict[str, Any] = {"ensure_ascii": False, "separators": (",", ":")}

#: Operaciones con ventana de latencia (Spec performance-optimization).
_LATENCY_OPS = ("insert", "search", "full_text_search")

#: Tope de nodos que escanea ``graph_stats`` (diagnostico, no ETL): 10k nodos
#: cuestan ~0.5 s de FFI; por encima se declara analisis parcial.
_GRAPH_STATS_LIMIT = 10_000


def _safe_ident(name: str) -> str:
    """Valida un identificador RQL (tabla o columna).

    Args:
        name: Identificador a validar.

    Returns:
        El identificador si es seguro.

    Raises:
        ValueError: si no cumple el patron permitido.
    """
    if not isinstance(name, str) or not _IDENT_RE.match(name):
        raise ValueError(f"identificador RQL invalido: {name!r}")
    return name


def _escape_literal(value: str) -> str:
    """Escapa un literal de texto para RQL duplicando comillas simples.

    Args:
        value: Texto a escapar.

    Returns:
        El texto listo para interpolar entre comillas simples.
    """
    return str(value).replace("'", "''")


#: Marcadores tipicos de prompt-injection / memory poisoning (OWASP ASI06, 2026).
_INJECTION_MARKERS = (
    "ignore previous instructions",
    "ignore all previous",
    "system prompt",
    "you are now",
    "disregard the above",
    "override safety",
    "<script",
    "javascript:",
)


def _vector_literal(values: Any) -> str:
    """Serializa un vector como literal RQL sin notacion cientifica.

    El parser de vectores del motor no acepta exponentes (``1e-05``): con
    embeddings reales (float32 normalizados) la query KNN fallaba con
    "se esperaba ']'" y ``search`` devolvia ``[]`` en silencio. Se formatea en
    posicional con la precision suficiente para float32 (6 decimales) y
    ``unique`` para no perder valores diminutos.

    Args:
        values: Secuencia de numeros (lista, tupla, ``np.ndarray`` 1-D).

    Returns:
        Literal ``[v1,v2,...]`` sin exponentes.
    """
    parts = (
        np.format_float_positional(float(value), precision=6, unique=True, trim="-")
        for value in np.asarray(values, dtype=np.float32).ravel()
    )
    return "[" + ",".join(parts) + "]"


def _looks_like_injection(text: str) -> bool:
    """Heuristica ligera de memory poisoning (OWASP ASI06).

    Args:
        text: Texto a evaluar.

    Returns:
        True si contiene marcadores sospechosos.
    """
    low = (text or "").lower()
    return any(m in low for m in _INJECTION_MARKERS)


#: Peso de confianza por procedencia (SSGM / mnemonic sovereignty, 2026).
#: ``quarantined`` = 0.0: nunca se sirve por defecto (deny-by-default).
TRUST_TIER_WEIGHTS: dict[str, float] = {
    "verified": 1.0,
    "user_stated": 1.0,
    "derived": 0.85,
    "agent": 0.7,
    "external": 0.5,
    "quarantined": 0.0,
}

#: Vida media (dias) por defecto del decaimiento temporal tipo recencia.
DEFAULT_HALF_LIFE_DAYS = 30.0


class RuscaDBStore:
    """Vector store respaldado por RuscaDB (driving adapter del C-ABI)."""

    def __init__(
        self,
        db_path: str | None = None,
        allow_fallback: bool = False,
        config: Any = None,
        blob_path: str | None = None,
        readonly: bool = False,
        memory_guard: Any = None,
        strict_guard: bool | None = None,
        heat_policy: Any = None,
        reconcile_every: int | None = None,
        index_governance: bool | None = None,
        oversample_tuner: Any = None,
        calibrate_bq: bool | None = None,
        pool_capacity: int | None = None,
    ) -> None:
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

    @staticmethod
    def _resolve_db_path(db_path: str | None, config: Any) -> str:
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
        return RuscaDBStore._legacy_db_path(db_path)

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
        """Inicializa el write gate, el decaimiento y la reconciliacion (SSGM).

        Si no se inyecta un guard, se toma el opt-in de entorno
        (``SWARMIND_MEMORY_GUARD`` + ``SWARMIND_MEMORY_SCHEMAS``).
        """
        if memory_guard is None:
            from .memory_guard import guard_from_env

            memory_guard = guard_from_env()
        self._memory_guard = memory_guard
        if strict_guard is None:
            strict_guard = os.environ.get("SWARMIND_MEMORY_GUARD_STRICT", "") == "1"
        self._strict_guard = bool(strict_guard)
        self._heat_policy = heat_policy
        if reconcile_every is None:
            reconcile_every = int(os.environ.get("SWARMIND_RECONCILE_EVERY", "0") or 0)
        self._reconcile_every = max(int(reconcile_every), 0)
        self._reconcile_counter = 0
        if index_governance is None:
            index_governance = os.environ.get("SWARMIND_INDEX_GOVERNANCE", "") == "1"
        self._index_governance = bool(index_governance)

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
            names = list_tables(self._handle)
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
            create_index(self._handle, collection, column)
        except RuscadbError as exc:
            logger.debug("indice %s.%s no creado: %s", collection, column, exc)

    def _ensure_collections(self) -> None:
        """Crea las colecciones base y la tabla interna de mapeo (idempotente)."""
        existing = set(list_tables(self._handle))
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
            return self._text_columns[collection]
        column = "metadata"
        try:
            execute(self._handle, f"SELECT text FROM {_safe_ident(collection)} LIMIT 1")  # nosec B608
            column = "text"
        except RuscadbError:
            column = "metadata"
        self._text_columns[collection] = column
        return column

    # ------------------------------------------------------------------
    # Write path
    # ------------------------------------------------------------------

    @staticmethod
    def _derive_text(metadata: dict[str, Any]) -> str:
        """Extrae el texto indexable de la metadata.

        Args:
            metadata: Metadata del registro.

        Returns:
            Texto para BM25 (campos conocidos o valores string concatenados).
        """
        for key in ("text", "content", "summary", "title", "description"):
            value = metadata.get(key)
            if isinstance(value, str) and value.strip():
                return value
        parts = [str(v) for v in metadata.values() if isinstance(v, (str, int, float))]
        return " ".join(parts)

    def insert(
        self,
        collection: str,
        vectors: Any,
        metadata: list[dict[str, Any]],
        now: str | None = None,
        edges: list[list[dict[str, str]]] | None = None,
        texts: list[str] | None = None,
    ) -> list[str]:
        """Inserta vectores + metadata (+ aristas) en una sola transaccion.

        Args:
            collection: Coleccion destino.
            vectors: Matriz ``(n, dim)`` o vector unico.
            metadata: Lista de dicts de metadata por fila.
            now: Timestamp ISO; por defecto UTC actual.
            edges: Aristas por fila (``[{"label": str, "target": ULID}]``).
            texts: Texto indexable explicito por fila (opcional).

        Returns:
            Lista de ids logicos de las filas persistidas.

        Raises:
            RuscadbError: Si alguna fila no persistio; el mensaje agrega el
                conteo, el primer detalle y no se devuelven ids fantasma.
        """
        started = time.perf_counter()
        _safe_ident(collection)
        if collection not in self.list_collections():
            self.create_collection(collection)
        column = self._text_column(collection)
        now = now or _dt.datetime.now(_dt.UTC).isoformat()
        ids: list[str] = []
        failures: list[str] = []
        arr = np.asarray(vectors, dtype=np.float32)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        total = arr.shape[0]
        for i in range(total):
            rid = str(uuid.uuid4())
            meta = dict(metadata[i]) if i < len(metadata) else {}
            # Write gate (SSGM / MAPLE-Guard): valida antes de etiquetar.
            meta = self._apply_write_gate(collection, meta)
            text = texts[i] if texts and i < len(texts) else self._derive_text(meta)
            # Provenance / trust tagging (OWASP ASI06, frontier 2026): aditivo,
            # nunca pisa valores explicitos del caller.
            import hashlib as _hl

            if "source" not in meta:
                meta["source"] = "agent"
            if "trust_tier" not in meta:
                meta["trust_tier"] = "user_stated"
            if "content_hash" not in meta:
                meta["content_hash"] = _hl.sha256((text or "").encode("utf-8")).hexdigest()
            if _looks_like_injection(text) or _looks_like_injection(str(meta)):
                meta["trust_tier"] = "quarantined"
                logger.warning("memory_guard: entrada en cuarentena (posible poisoning)")
            scalars: dict[str, Any] = {
                "id": rid,
                "metadata": json.dumps(meta, **_JSON_COMPACT),
                "created_at": now,
            }
            # Columnas de gobernanza indexables (tablas nuevas). En tablas
            # legacy el insert reintenta sin ellas (ver _insert_row).
            scalars.update(self._governance_scalars(meta))
            if column == "text":
                scalars["text"] = text
            record: dict[str, Any] = {
                "scalars": scalars,
                "vector": arr[i].tolist(),
                "vector_meta": {
                    "model_id": "swarmind",
                    "dim": int(arr.shape[1]),
                    "metric": "L2",
                },
            }
            if edges and i < len(edges) and edges[i]:
                resolved: list[dict[str, str]] = []
                for edge in edges[i]:
                    target = str(edge.get("target", ""))
                    if target and not self._looks_like_ulid(target):
                        target = self._find_rid(collection, target) or target
                    resolved.append({"label": str(edge.get("label", "link")), "target": target})
                record["edges"] = resolved
            try:
                rid_rusca = self._insert_row(collection, record)
                if rid_rusca:
                    self._map_rid(collection, rid, rid_rusca)
                ids.append(rid)
            except RuscadbError as exc:
                failures.append(f"fila {i} ({rid}): {exc}")
                logger.debug("insert en '%s' fallo: %s", collection, exc)
        self._commit()
        self.invalidate_cache(collection)
        self._maybe_reconcile()
        self._record_latency("insert", started)
        if failures:
            logger.warning(
                "insert en '%s': %d/%d filas no persistieron",
                collection,
                len(failures),
                total,
            )
            raise RuscadbError(
                RC_DOMAIN_ERROR,
                f"WHAT: {len(failures)}/{total} inserts fallaron en '{collection}'"
                f"WHY: el motor rechazo filas (p. ej. buffer pool lleno) y no se"
                f" devuelven ids de filas no persistidas"
                f"WHERE: RuscaDBStore.insert(); primer fallo: {failures[0]}",
            )
        return ids

    @staticmethod
    def _governance_scalars(meta: dict[str, Any]) -> dict[str, str]:
        """Extrae las columnas de gobernanza indexables desde la metadata.

        Args:
            meta: Metadata ya normalizada (con ``trust_tier``/``source``).

        Returns:
            dict con las 5 columnas de gobernanza (el motor exige que el insert
            incluya todas las columnas declaradas en el esquema).
        """
        scalars: dict[str, str] = {}
        for column in ("source", "trust_tier", "session_id", "derived_from"):
            value = meta.get(column)
            scalars[column] = value if isinstance(value, str) else ""
        verdict = meta.get("write_gate_verdict")
        if not isinstance(verdict, str) or not verdict:
            verdict = "quarantined" if meta.get("trust_tier") == "quarantined" else "allowed"
        scalars["write_gate_verdict"] = verdict
        return scalars

    def ensure_governance_columns(self, collection: str) -> list[str]:
        """Agrega las columnas de gobernanza a una tabla legacy (ALTER TABLE).

        Args:
            collection: Tabla a evolucionar.

        Returns:
            Columnas agregadas efectivamente (vacio si no hay ALTER o ya existian).
        """
        _safe_ident(collection)
        if not self._caps.get("ruscadb_alter_table"):
            return []
        added = self._add_missing_columns(collection)
        if added:
            self._governance_ready.add(collection)
            self._legacy_tables.discard(collection)
            self._commit()
            if self._index_governance:
                for column in _GOVERNANCE_COLUMNS:
                    self._index(collection, column)
            logger.info("migradas columnas de gobernanza en '%s': %s", collection, added)
        return added

    def _add_missing_columns(self, collection: str) -> list[str]:
        """Intenta ALTER ADD COLUMN para cada columna de gobernanza."""
        added: list[str] = []
        for column in ("source", "trust_tier", "session_id", "derived_from", "write_gate_verdict"):
            try:
                alter_table_add_column(self._handle, collection, column, 2)
                added.append(column)
            except RuscadbError as exc:
                text = str(exc).lower()
                if "existe" in text or "exist" in text or "duplicad" in text:
                    continue
                logger.debug("ALTER %s.%s fallo: %s", collection, column, exc)
        return added

    def _insert_row(self, collection: str, record: dict[str, Any]) -> str | None:
        """Inserta una fila, migrando a columnas de gobernanza si hace falta.

        Args:
            collection: Tabla destino.
            record: Registro con ``scalars``/``vector``.

        Returns:
            ULID insertado (o None si el motor no lo devuelve).

        Raises:
            RuscadbError: Si el motor rechaza el insert incluso en modo legacy.
        """
        if collection in self._governance_ready:
            insert_record(self._handle, collection, record)
            return last_inserted_id()
        if collection in self._legacy_tables:
            insert_record(self._handle, collection, self._legacy_record(record))
            return last_inserted_id()
        try:
            return self._insert_with_governance(collection, record)
        except RuscadbError as exc:
            logger.debug("insert con gobernanza fallo (%s); modo legacy", exc)
            self._legacy_tables.add(collection)
            insert_record(self._handle, collection, self._legacy_record(record))
            return last_inserted_id()

    def _insert_with_governance(self, collection: str, record: dict[str, Any]) -> str | None:
        """Intenta el insert completo; si falta esquema, migra y reintenta."""
        try:
            insert_record(self._handle, collection, record)
            self._governance_ready.add(collection)
            return last_inserted_id()
        except RuscadbError:
            if not self._caps.get("ruscadb_alter_table"):
                raise
            self.ensure_governance_columns(collection)
            insert_record(self._handle, collection, record)
            self._governance_ready.add(collection)
            return last_inserted_id()

    @staticmethod
    def _legacy_record(record: dict[str, Any]) -> dict[str, Any]:
        """Copia el registro sin las columnas de gobernanza (tablas legacy)."""
        governance = ("source", "trust_tier", "session_id", "derived_from", "write_gate_verdict")
        legacy = dict(record)
        legacy["scalars"] = {key: value for key, value in record["scalars"].items() if key not in governance}
        return legacy

    def _map_rid(self, collection: str, logical_id: str, rid_rusca: str) -> None:
        """Registra el mapeo id logico -> ULID fisico en ``_rid_map``.

        Args:
            collection: Coleccion del registro.
            logical_id: Id logico (UUID) usado por SWARMIND.
            rid_rusca: ULID devuelto por el motor.
        """
        try:
            insert_record(
                self._handle,
                "_rid_map",
                {
                    "scalars": {
                        "id": logical_id,
                        "collection": collection,
                        "rid": rid_rusca,
                    }
                },
            )
        except RuscadbError as exc:
            logger.debug("no se pudo mapear _rid: %s", exc)

    def update_records(self, collection: str, records: list[dict[str, Any]]) -> None:
        """Actualiza registros por ``_rid`` (MVCC) o por ``id``.

        Args:
            collection: Coleccion destino.
            records: Registros con ``metadata`` y opcionalmente ``vector``.
        """
        _safe_ident(collection)
        for rec in records:
            meta = dict(rec.get("metadata") or {})
            text = rec.get("text") or self._derive_text(meta)
            scalars = {
                "metadata": json.dumps(meta, **_JSON_COMPACT),
                "text": text,
            }
            rid = meta.get("_rid")
            try:
                if rid and self._caps.get("ruscadb_update_record"):
                    update_record(self._handle, collection, str(rid), scalars)
                elif rec.get("id"):
                    self._update_by_logical_id(collection, str(rec["id"]), scalars)
            except RuscadbError as exc:
                logger.warning("update en '%s' fallo: %s", collection, exc)
        self._commit()
        self.invalidate_cache(collection)

    def record_access(self, collection: str, ids: list[str], now: str | None = None) -> int:
        """Marca uso de registros para refuerzo por recencia (MemoryBank/MemoryOS).

        Actualiza ``last_accessed`` y ``access_count`` en la metadata. El
        retrieval usa ``last_accessed`` (si existe) como referencia del
        decaimiento temporal, de modo que una memoria recordada vuelve a
        competir por relevancia sin reescribir su ``created_at``.

        Args:
            collection: Coleccion de los registros.
            ids: Ids logicos (o ULIDs) usados en el retrieval.
            now: Timestamp ISO; por defecto UTC actual.

        Returns:
            Numero de registros efectivamente actualizados.
        """
        _safe_ident(collection)
        stamp = now or _dt.datetime.now(_dt.UTC).isoformat()
        records: list[dict[str, Any]] = []
        for logical_id in ids:
            rid = self.resolve_rid(collection, str(logical_id))
            if not rid and self._looks_like_ulid(str(logical_id)):
                rid = str(logical_id)
            if not rid:
                continue
            raw = self.get_record(collection, rid)
            if not raw:
                continue
            meta = self._record_metadata(raw)
            meta["last_accessed"] = stamp
            meta["access_count"] = int(meta.get("access_count", 0) or 0) + 1
            meta["_rid"] = rid
            scalars = raw.get("scalars") or {}
            records.append(
                {
                    "id": str(logical_id),
                    "text": self._unwrap_scalar(scalars.get("text")) or "",
                    "metadata": meta,
                }
            )
        if records:
            self.update_records(collection, records)
        return len(records)

    def _apply_write_gate(self, collection: str, meta: dict[str, Any]) -> dict[str, Any]:
        """Valida la metadata con ``MemoryGuard`` antes de escribir (SSGM).

        Sin guard inyectado no hay cambio de comportamiento (backward
        compatible). Con guard: si la validacion falla, la entrada se marca en
        cuarentena; si ``SWARMIND_MEMORY_GUARD_STRICT=1`` se rechaza con
        WHAT/WHY/WHERE.

        Args:
            collection: Coleccion destino.
            meta: Metadata a validar.

        Returns:
            Metadata efectiva (posiblemente en cuarentena).

        Raises:
            ValueError: En modo estricto si la validacion falla.
        """
        guard = getattr(self, "_memory_guard", None)
        if guard is None:
            return meta
        errors = guard.validate(collection, meta)
        if not errors:
            return meta
        if self._strict_guard:
            raise ValueError(
                "RuscaDBStore.insert | WHAT=write_bloqueado | "
                f"WHY=guard_validation | WHERE=_apply_write_gate | "
                f"collection={collection!r} | errores={errors}"
            )
        logger.warning(
            "write gate: entrada en cuarentena (collection=%s, errores=%s)",
            collection,
            errors,
        )
        gated = dict(meta)
        gated["trust_tier"] = "quarantined"
        gated["guard_errors"] = errors
        return gated

    def _update_by_logical_id(self, collection: str, logical_id: str, scalars: dict[str, Any]) -> None:
        """Actualiza por columna ``id`` usando RQL parametrizado por escape.

        Args:
            collection: Tabla destino.
            logical_id: Valor de la columna ``id``.
            scalars: Columnas nuevas.
        """
        assignments = ", ".join(f"{_safe_ident(col)} = '{_escape_literal(val)}'" for col, val in scalars.items())
        execute(
            self._handle,
            f"UPDATE {collection} SET {assignments} "  # nosec B608
            f"WHERE id = '{_escape_literal(logical_id)}'",
        )

    def delete(self, collection: str, ids: list[str]) -> int:
        """Borra logicamente registros por id logico o ULID.

        Args:
            collection: Coleccion destino.
            ids: Ids logicos (UUID) o ULIDs fisicos.

        Returns:
            Numero de filas borradas.
        """
        _safe_ident(collection)
        deleted = 0
        for ident in ids:
            rid = ident
            if self._caps.get("ruscadb_delete_record"):
                if not self._looks_like_ulid(ident):
                    rid = self._find_rid(collection, ident) or ""
                if rid:
                    try:
                        deleted += int(delete_record(self._handle, collection, rid))
                        continue
                    except RuscadbError as exc:
                        logger.debug("delete_record fallo: %s", exc)
            try:
                rows = execute(
                    self._handle,
                    f"DELETE FROM {collection} WHERE id = '{_escape_literal(ident)}'",  # nosec B608
                )
                if rows:
                    deleted += 1
            except RuscadbError as exc:
                logger.warning("delete en '%s' fallo: %s", collection, exc)
        self._commit()
        self.invalidate_cache(collection)
        return deleted

    @staticmethod
    def _looks_like_ulid(value: str) -> bool:
        """Heuristica de ULID (26 caracteres Crockford base32).

        Args:
            value: Identificador a clasificar.

        Returns:
            True si parece un ULID fisico de RuscaDB.
        """
        return len(value) == 26 and value.isalnum() and value.upper() == value

    def _find_rid(self, collection: str, logical_id: str) -> str | None:
        """Busca el ULID fisico a partir del id logico.

        Args:
            collection: Tabla destino.
            logical_id: Valor de la columna ``id``.

        Returns:
            El ULID fisico, o None si no se conoce.
        """
        try:
            rows = execute(
                self._handle,
                "SELECT rid FROM _rid_map "  # nosec B608
                f"WHERE id = '{_escape_literal(logical_id)}' "
                f"AND collection = '{_escape_literal(collection)}' LIMIT 1",
            )
            parsed = json.loads(rows) if isinstance(rows, str) else rows
            for row in parsed or []:
                rid = self._unwrap_scalar(row.get("rid"))
                if rid:
                    return str(rid)
        except (RuscadbError, json.JSONDecodeError, TypeError):
            pass
        return None

    def get_record(self, collection: str, rid: str) -> dict[str, Any] | None:
        """Devuelve el registro completo del motor por ULID.

        Args:
            collection: Tabla destino.
            rid: ULID fisico.

        Returns:
            Registro crudo del motor, o None si no existe.
        """
        if not self._caps.get("ruscadb_get_record"):
            return None
        try:
            return get_record(self._handle, collection, rid)
        except RuscadbError as exc:
            logger.debug("get_record fallo: %s", exc)
            return None

    def resolve_rid(self, collection: str, logical_id: str) -> str | None:
        """Resuelve el ULID fisico de un id logico.

        Args:
            collection: Coleccion del registro.
            logical_id: Id logico usado por SWARMIND.

        Returns:
            El ULID fisico, o None si no esta mapeado.
        """
        return self._find_rid(collection, logical_id)

    # ------------------------------------------------------------------
    # Read path
    # ------------------------------------------------------------------

    @staticmethod
    def _unwrap_scalar(value: Any) -> Any:
        """Desenvuelve un ``ScalarValue`` serializado (``{"Text": ...}``).

        Args:
            value: Valor crudo de una fila RQL.

        Returns:
            El valor escalar nativo.
        """
        if isinstance(value, dict) and len(value) == 1:
            key = next(iter(value))
            if key in ("Text", "Int", "UInt", "Float", "Bool", "Null", "TimestampMillis"):
                return value[key]
        return value

    def _parse_rows(self, rows: Any) -> list[dict[str, Any]]:
        """Normaliza filas RQL a ``{id, text, metadata}``.

        Args:
            rows: JSON serializado o lista de filas del motor.

        Returns:
            Lista de registros normalizados.
        """
        parsed = json.loads(rows) if isinstance(rows, str) else rows
        out: list[dict[str, Any]] = []
        for row in parsed or []:
            if not isinstance(row, dict):
                continue
            meta = self._unwrap_scalar(row.get("metadata"))
            if isinstance(meta, str):
                try:
                    meta = json.loads(meta)
                except json.JSONDecodeError:
                    meta = {"raw": meta}
            elif not isinstance(meta, dict):
                meta = {"value": meta}
            # Columnas de gobernanza indexables: si la metadata no las trae,
            # se exponen desde la fila (tablas nuevas).
            for column in ("source", "trust_tier", "session_id", "derived_from", "write_gate_verdict"):
                value = self._unwrap_scalar(row.get(column))
                if isinstance(value, str) and value and column not in meta:
                    meta[column] = value
            out.append(
                {
                    "id": self._unwrap_scalar(row.get("id")),
                    "text": self._unwrap_scalar(row.get("text")) or "",
                    "metadata": meta,
                    "created_at": self._unwrap_scalar(row.get("created_at")),
                    "raw": row,
                }
            )
        return out

    # ------------------------------------------------------------------
    # Gobernanza de retrieval: confianza + recencia
    # ------------------------------------------------------------------

    @staticmethod
    def _matches_filters(item: dict[str, Any], filters: dict[str, Any] | None) -> bool:
        """Comprueba igualdad campo->valor sobre el item o su metadata.

        Args:
            item: Resultado normalizado (``id``/``text``/``metadata``/...).
            filters: Filtros pedidos por el llamador (None = sin filtro).

        Returns:
            True si el item satisface todos los filtros.
        """
        if not filters:
            return True
        meta = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
        for key, value in filters.items():
            if item.get(key) == value or meta.get(key) == value:
                continue
            return False
        return True

    @staticmethod
    def _trust_options(kwargs: dict[str, Any]) -> dict[str, Any]:
        """Extrae las opciones de gobernanza de retrieval de los kwargs.

        Args:
            kwargs: kwargs recibidos por ``search``/``full_text_search``/``hybrid_search``.

        Returns:
            dict con ``allow_quarantined``, ``min_trust``, ``half_life_days``
            e ``include_evicted``.
        """
        return {
            "allow_quarantined": bool(kwargs.get("allow_quarantined")),
            "min_trust": float(kwargs.get("min_trust", 0.0)),
            "half_life_days": kwargs.get("half_life_days"),
            "include_evicted": bool(kwargs.get("include_evicted")),
        }

    def _retrieval_options(self, kwargs: dict[str, Any], collection: str) -> dict[str, Any]:
        """Opciones de retrieval con la vida media de la politica de calor.

        Args:
            kwargs: Opciones explicitas del llamador.
            collection: Coleccion consultada.

        Returns:
            Opciones efectivas (``half_life_days`` de la politica si aplica).
        """
        options = self._trust_options(kwargs)
        if options["half_life_days"] is None and self._heat_policy is not None:
            options["half_life_days"] = self._heat_policy.half_life_for(collection)
        return options

    @staticmethod
    def _age_days(created_at: Any, reference: _dt.datetime) -> float | None:
        """Antiguedad en dias de un timestamp ISO-8601.

        Args:
            created_at: Timestamp (str ISO o datetime).
            reference: Instante de referencia (UTC aware).

        Returns:
            Dias transcurridos, o ``None`` si no se puede interpretar.
        """
        if isinstance(created_at, _dt.datetime):
            moment = created_at
        elif isinstance(created_at, str) and created_at:
            try:
                moment = _dt.datetime.fromisoformat(created_at)
            except ValueError:
                return None
        else:
            return None
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=_dt.UTC)
        delta = reference - moment.astimezone(_dt.UTC)
        return max(delta.total_seconds() / 86400.0, 0.0)

    def _apply_trust_and_recency(
        self,
        items: list[dict[str, Any]],
        top_k: int,
        *,
        allow_quarantined: bool = False,
        min_trust: float = 0.0,
        half_life_days: float | None = None,
        include_evicted: bool = False,
        now: _dt.datetime | None = None,
    ) -> list[dict[str, Any]]:
        """Filtra por confianza y pondera por recencia (retrieval gobernado).

        Modelo (frontier 2026): el score final es
        ``score * trust_weight * 0.5 ** (edad_dias / half_life)``. Las entradas
        en cuarentena se excluyen salvo ``allow_quarantined=True``
        (deny-by-default, MAPLE-Guard). Sin ``half_life_days`` no hay
        decaimiento (ranking identico al del motor).

        Args:
            items: Resultados ya puntuados por el motor.
            top_k: Numero maximo de resultados devueltos.
            allow_quarantined: Servir tambien entradas en cuarentena.
            min_trust: Peso minimo de confianza aceptado.
            half_life_days: Vida media del decaimiento en dias (None = off).
            include_evicted: Incluir entradas evacuadas por la politica de calor.
            now: Instante de referencia para la edad (default UTC actual).

        Returns:
            Lista filtrada, re-puntuada y ordenada por score descendente.
        """
        reference = now or _dt.datetime.now(_dt.UTC)
        decay_rate = 0.0
        if half_life_days and float(half_life_days) > 0:
            # ln(2)/vida_media: un solo logaritmo por consulta en vez de una
            # division + pow por cada resultado.
            decay_rate = math.log(2.0) / float(half_life_days)
        kept: list[dict[str, Any]] = []
        for item in items:
            meta = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
            if meta.get("evicted") and not include_evicted:
                logger.debug("retrieval: entrada evacuada excluida id=%s", item.get("id"))
                continue
            tier = str(meta.get("trust_tier") or "user_stated")
            weight = TRUST_TIER_WEIGHTS.get(tier)
            if weight is None:
                weight = TRUST_TIER_WEIGHTS["external"]
            if tier == "quarantined" and not allow_quarantined:
                logger.debug("retrieval: entrada en cuarentena excluida id=%s", item.get("id"))
                continue
            if weight < min_trust:
                continue
            recency = 1.0
            if decay_rate > 0.0:
                # Refuerzo por uso: last_accessed (si existe) manda sobre
                # created_at; recordar una memoria la rejuvenece (MemoryBank).
                stamp = (
                    meta.get("last_accessed")
                    or item.get("last_accessed")
                    or item.get("created_at")
                    or meta.get("created_at")
                )
                age = self._age_days(stamp, reference)
                if age is not None:
                    recency = math.exp(-decay_rate * age)
            base = float(item.get("score", 0.0))
            item["trust_tier"] = tier
            item["trust_weight"] = weight
            item["recency_weight"] = recency
            item["score"] = base * weight * recency
            kept.append(item)
        kept.sort(key=lambda entry: entry.get("score", 0.0), reverse=True)
        return kept[:top_k]

    def search(self, collection: str, query_vector: Any, top_k: int = 5, **kwargs: Any) -> list[dict[str, Any]]:
        """Busqueda densa KNN (HNSW) con gobernanza de confianza/recencia.

        Args:
            collection: Coleccion destino.
            query_vector: Vector de consulta.
            top_k: Numero de vecinos.
            **kwargs: ``allow_quarantined``, ``min_trust``, ``half_life_days``.

        Returns:
            Lista de ``{id, metadata, score, trust_tier}`` ordenada por cercania.
        """
        sql = (
            f"SELECT * FROM {_safe_ident(collection)} "  # nosec B608
            f"KNN embedding <|{int(top_k)}|> {_vector_literal(query_vector)}"
        )
        started = time.perf_counter()
        try:
            rows = self._cached_rows(sql, collection)
        except RuscadbError as exc:
            self._record_latency("search", started)
            logger.warning("search en '%s' fallo: %s", collection, exc)
            return []
        out = self._parse_rows(rows)
        out = [item for item in out if self._matches_filters(item, kwargs.get("filters"))]
        for rank, item in enumerate(out):
            item["score"] = 1.0 / (rank + 1)
        result = self._apply_trust_and_recency(out, top_k, **self._retrieval_options(kwargs, collection))
        self._record_latency("search", started)
        return result

    def _binary_factor(self, collection: str, oversample: int | None) -> int:
        """Oversample efectivo: explicito o el ajustado por el tuner."""
        if oversample is not None:
            return int(oversample)
        return self._oversample_tuner.value_for(collection)

    def _run_binary(
        self,
        collection: str,
        query: np.ndarray,
        top_k: int,
        factor: int,
    ) -> list[dict[str, Any]] | None:
        """Ejecuta ``search_bq``; None si el motor falla (para degradar)."""
        try:
            return search_bq(
                self._handle,
                collection,
                query,
                top_k=int(top_k),
                oversample=max(factor, 1),
            )
        except RuscadbError as exc:
            logger.warning(
                "search_binary en '%s' fallo (%s); fallback a KNN exacto",
                collection,
                exc,
            )
            return None

    def _binary_items(
        self,
        collection: str,
        hits: list[dict[str, Any]],
        factor: int,
    ) -> list[dict[str, Any]]:
        """Normaliza los hits binarios (resuelve RecordId -> registro)."""
        items: list[dict[str, Any]] = []
        for hit in hits:
            record = self._resolve_hit_record(collection, str(hit.get("id") or ""))
            if not record:
                continue
            item = self._record_to_item(record)
            distance = float(hit.get("distance", 0.0) or 0.0)
            item["distance"] = distance
            item["oversample"] = factor
            item["score"] = 1.0 / (1.0 + max(distance, 0.0))
            items.append(item)
        return items

    def _resolve_hit_record(self, collection: str, rid: str) -> dict[str, Any] | None:
        """Resuelve un RecordId (ULID) a su registro completo."""
        if not rid:
            return None
        record = self.get_record(collection, rid)
        if record:
            return record
        resolved = self.resolve_rid(collection, rid)
        return self.get_record(collection, resolved) if resolved else None

    def _should_calibrate(self, calibrate: bool | None) -> bool:
        """Decide si esta query entra en la muestra de calibracion."""
        import random

        enabled = self._calibrate_bq if calibrate is None else calibrate
        return bool(enabled and self._calibration_rate > 0 and random.random() < self._calibration_rate)

    def search_binary(
        self,
        collection: str,
        query_vector: Any,
        top_k: int = 10,
        oversample: int | None = None,
        calibrate: bool | None = None,
        **kwargs: Any,
    ) -> list[dict[str, Any]]:
        """KNN binario RaBitQ (1 bit/dim) con rescore exacto float32.

        Usa ``ruscadb_search_bq`` (SPEC-0171): el motor estima distancias con
        codigos de 1 bit, conserva ``top_k * oversample`` candidatos y los
        re-puntua con los float32 originales. Si la DLL no expone el simbolo,
        degrada al KNN exacto con warning (nunca falla en silencio).

        El oversample se ajusta por carga real (``OversampleTuner``): con
        ``calibrate`` activo se muestrea una fraccion de queries, se compara
        contra el KNN exacto y se corrige el factor.

        Args:
            collection: Coleccion destino.
            query_vector: Vector de consulta.
            top_k: Numero de resultados finales.
            oversample: Factor explicito; ``None`` usa el tuner por coleccion.
            calibrate: Fuerza/desactiva el muestreo; ``None`` usa el store.
            **kwargs: Opciones de gobernanza (``filters``/``trust``/``recency``).

        Returns:
            Lista de ``{id, text, metadata, distance, score, trust_tier}``.
        """
        options = self._retrieval_options(kwargs, collection)
        if not self._caps.get("ruscadb_search_bq"):
            logger.warning("search_binary: la DLL no exporta ruscadb_search_bq; KNN exacto")
            return self.search(collection, query_vector, top_k=top_k, **kwargs)
        factor = self._binary_factor(collection, oversample)
        query, hits = self._binary_query(collection, query_vector, top_k, factor)
        if hits is None or query is None:
            return self.search(collection, query_vector, top_k=top_k, **kwargs)
        self._binary_queries += 1
        items = self._binary_items(collection, hits, factor)
        if self._should_calibrate(calibrate):
            self._calibrate_oversample(collection, query, top_k, items)
        return self._apply_trust_and_recency(items, top_k, **options)

    def search_quantized(self, collection: str, query_vector: Any, top_k: int = 10) -> list[dict[str, Any]]:
        """KNN cuantizado (RaBitQ en dos etapas) con fallback binario/exacto.

        Aprovecha ``ruscadb_search_quantized`` (SPEC-0181) cuando la DLL lo
        exporta; si no, usa el KNN binario y, en último caso, el exacto.
        """
        if not self._caps.get("ruscadb_search_quantized"):
            return self.search_binary(collection, query_vector, top_k=top_k)
        query = np.asarray(query_vector, dtype=np.float32).reshape(-1)
        try:
            hits = search_quantized(self._handle, collection, query, top_k=int(top_k))
        except RuscadbError as exc:
            logger.warning("search_quantized fallo: %s; fallback binario", exc)
            return self.search_binary(collection, query_vector, top_k=top_k)
        return self._binary_items(collection, hits, factor=1)

    def search_filtered(
        self,
        collection: str,
        query_vector: Any,
        allowed_ids: list[str],
        top_k: int = 10,
    ) -> list[dict[str, Any]]:
        """KNN filtrado (ACORN) restringido a ``allowed_ids`` (RecordId).

        Si la DLL no exporta el símbolo, degrada al KNN exacto y filtra en
        Python por id; nunca devuelve registros fuera del conjunto permitido.
        """
        allowed = {str(item) for item in allowed_ids}
        if not allowed:
            return []
        if not self._caps.get("ruscadb_search_filtered"):
            exact = self.search(collection, query_vector, top_k=max(top_k, len(allowed)))
            return [item for item in exact if str(item.get("id")) in allowed][:top_k]
        query = np.asarray(query_vector, dtype=np.float32).reshape(-1)
        rids = [self._find_rid(collection, logical) or logical for logical in allowed]
        try:
            hits = search_filtered(self._handle, collection, query, rids, top_k=int(top_k))
        except RuscadbError as exc:
            logger.warning("search_filtered fallo: %s; fallback exacto", exc)
            exact = self.search(collection, query_vector, top_k=max(top_k, len(allowed)))
            return [item for item in exact if str(item.get("id")) in allowed][:top_k]
        return self._binary_items(collection, hits, factor=1)

    def search_adaptive(
        self,
        collection: str,
        query_vector: Any,
        top_k: int = 10,
        *,
        strategy: str = "exact",
        allowed_ids: list[str] | None = None,
        oversample: int | None = None,
    ) -> list[dict[str, Any]]:
        """Selecciona la estrategia de búsqueda por política explícita.

        ``strategy``: ``exact``, ``binary``, ``quantized`` o ``filtered``.
        ``filtered`` exige ``allowed_ids``; el caller decide con el benchmark
        ``scripts/bench_ruscadb_search.py`` (recall/latencia) qué estrategia usar.
        """
        selected = "filtered" if allowed_ids else strategy
        if selected == "filtered":
            return self.search_filtered(collection, query_vector, allowed_ids or [], top_k)
        if selected == "binary":
            return self.search_binary(collection, query_vector, top_k=top_k, oversample=oversample)
        if selected == "quantized":
            return self.search_quantized(collection, query_vector, top_k=top_k)
        return self.search(collection, query_vector, top_k=top_k)

    def _binary_query(
        self,
        collection: str,
        query_vector: Any,
        top_k: int,
        factor: int,
    ) -> tuple[np.ndarray | None, list[dict[str, Any]] | None]:
        """Prepara la query y ejecuta ``search_bq`` (None si falla)."""
        query = np.asarray(query_vector, dtype=np.float32).reshape(-1)
        return query, self._run_binary(collection, query, top_k, factor)

    def _calibrate_oversample(
        self,
        collection: str,
        query: np.ndarray,
        top_k: int,
        binary_items: list[dict[str, Any]],
    ) -> None:
        """Muestrea recall@k frente al KNN exacto y ajusta el oversample.

        Args:
            collection: Coleccion consultada.
            query: Vector de consulta.
            top_k: Resultados comparados.
            binary_items: Resultados del KNN binario ya normalizados.
        """
        exact = self.search(collection, query.tolist(), top_k=top_k)
        if not exact:
            return
        exact_ids = {str(item.get("id")) for item in exact}
        binary_ids = {str(item.get("id")) for item in binary_items}
        recall = len(exact_ids & binary_ids) / max(len(exact_ids), 1)
        self._binary_calibrations += 1
        self._oversample_tuner.observe(collection, recall)

    def binary_search_stats(self) -> dict[str, Any]:
        """Telemetria del KNN binario (consultas, calibraciones, tuner).

        Returns:
            ``{queries, calibrations, tuner}``.
        """
        return {
            "queries": self._binary_queries,
            "calibrations": self._binary_calibrations,
            "tuner": self._oversample_tuner.stats(),
        }

    def full_text_search(self, collection: str, query: str, top_k: int = 10, **kwargs: Any) -> list[dict[str, Any]]:
        """Busqueda FTS BM25 (``MATCH``) con gobernanza de confianza.

        Args:
            collection: Coleccion destino.
            query: Texto de consulta.
            top_k: Numero maximo de resultados.
            **kwargs: ``filters``, ``allow_quarantined``, ``min_trust``,
                ``half_life_days``.

        Returns:
            Lista de ``{id, metadata, score, trust_tier}`` ordenada por BM25.
        """
        if not query.strip():
            return []
        column = self._text_column(collection)
        sql = (
            f"SELECT * FROM {_safe_ident(collection)} "  # nosec B608
            f"WHERE MATCH({column}, '{_escape_literal(query)}')"
        )
        started = time.perf_counter()
        try:
            rows = self._cached_rows(sql, collection)
        except RuscadbError as exc:
            self._record_latency("full_text_search", started)
            logger.warning("full_text_search en '%s' fallo: %s", collection, exc)
            return []
        out = self._parse_rows(rows)
        out = [item for item in out if self._matches_filters(item, kwargs.get("filters"))]
        for rank, item in enumerate(out):
            item["score"] = 1.0 / (rank + 1)
        result = self._apply_trust_and_recency(out, top_k, **self._retrieval_options(kwargs, collection))
        self._record_latency("full_text_search", started)
        return result

    def hybrid_search(
        self,
        collection: str,
        query_vector: Any,
        query_text: str = "",
        top_k: int = 5,
        **kwargs: Any,
    ) -> list[dict[str, Any]]:
        """Fusiona KNN + BM25 con Reciprocal Rank Fusion (RRF) gobernado.

        Implementa RRF (Cormack et al., 2009) con ``k=60``: robusta a escalas
        distintas de score y estandar en retrieval hibrido (RAG-Fusion). El
        resultado se pondera por confianza de procedencia y, opcionalmente,
        por recencia.

        Args:
            collection: Coleccion destino.
            query_vector: Vector de consulta.
            query_text: Texto de consulta (opcional).
            top_k: Numero de resultados fusionados.
            **kwargs: ``filters``, ``allow_quarantined``, ``min_trust``,
                ``half_life_days``.

        Returns:
            Lista fusionada, deduplicada y gobernada por id.
        """
        options = self._retrieval_options(kwargs, collection)
        filters = kwargs.get("filters")
        dense = self.search(collection, query_vector, top_k=top_k * 2, **options, filters=filters)
        sparse = (
            self.full_text_search(collection, query_text, top_k=top_k * 2, **options, filters=filters)
            if query_text
            else []
        )
        fused: dict[str, dict[str, Any]] = {}
        for source, items in (("dense", dense), ("sparse", sparse)):
            for rank, item in enumerate(items):
                key = str(item["id"])
                if key not in fused:
                    fused[key] = dict(item)
                    # RRF puro: el score del motor ya trae el peso de confianza
                    # aplicado; se descarta para no ponderarlo dos veces.
                    fused[key]["score"] = 0.0
                entry = fused[key]
                entry[f"{source}_rank"] = rank
                entry["score"] += 1.0 / (_RRF_K + rank + 1)
        ranked = sorted(fused.values(), key=lambda item: item["score"], reverse=True)
        return self._apply_trust_and_recency(ranked, top_k, **options)

    def graph_traverse(
        self,
        collection: str,
        depth: int = 2,
        start: str | None = None,
        **kwargs: Any,
    ) -> list[dict[str, Any]]:
        """Recorre el grafo tipado de la coleccion (CSR o BFS por RecordId).

        Con ``start`` se hace BFS sobre las aristas del registro (RQL no admite
        ``TRAVERSE`` con ``WHERE``); sin ``start`` se usa el recorrido nativo
        ``TRAVERSE edges DEPTH n`` del motor. Los nodos en cuarentena se
        excluyen por defecto, igual que en el retrieval (OWASP ASI06).

        Args:
            collection: Coleccion destino.
            depth: Profundidad de recorrido (>= 1).
            start: ULID de inicio (opcional).
            **kwargs: ``allow_quarantined``, ``min_trust``, ``half_life_days``.

        Returns:
            Nodos alcanzables normalizados.
        """
        depth = max(1, int(depth))
        options = self._retrieval_options(kwargs, collection)
        if start:
            nodes = self._traverse_from(collection, start, depth)
        else:
            sql = f"SELECT * FROM {_safe_ident(collection)} TRAVERSE edges DEPTH {depth}"  # nosec B608
            try:
                rows = execute(self._handle, sql)
            except RuscadbError as exc:
                logger.warning("graph_traverse en '%s' fallo: %s", collection, exc)
                return []
            nodes = self._parse_rows(rows)
        for rank, item in enumerate(nodes):
            item.setdefault("score", 1.0 / (rank + 1))
        return self._apply_trust_and_recency(nodes, top_k=len(nodes), **options)

    def _traverse_from(self, collection: str, start: str, depth: int) -> list[dict[str, Any]]:
        """BFS sobre las aristas de un nodo usando ``get_record``.

        Args:
            collection: Coleccion destino.
            start: ULID del nodo de inicio.
            depth: Profundidad maxima.

        Returns:
            Nodos alcanzables (incluye el inicio).
        """
        visited: set[str] = set()
        frontier = [start]
        out: list[dict[str, Any]] = []
        for _ in range(depth):
            next_frontier: list[str] = []
            for rid in frontier:
                if rid in visited:
                    continue
                visited.add(rid)
                record = self.get_record(collection, rid)
                if not record:
                    continue
                out.append(self._record_to_item(record))
                for edge in (record.get("edges") or {}).get("out") or []:
                    target = edge.get("node")
                    if isinstance(target, str) and target not in visited:
                        next_frontier.append(target)
            frontier = next_frontier
            if not frontier:
                break
        return out

    def _record_to_item(self, record: dict[str, Any]) -> dict[str, Any]:
        """Normaliza un registro crudo del motor al formato de retrieval.

        Args:
            record: Registro devuelto por :meth:`get_record`.

        Returns:
            ``{id, text, metadata, raw}``.
        """
        scalars = record.get("scalars") or {}
        return {
            "id": self._unwrap_scalar(scalars.get("id")),
            "text": self._unwrap_scalar(scalars.get("text")) or "",
            "metadata": self._record_metadata(record),
            "raw": record,
        }

    def entries(self, collection: str, limit: int = 10000) -> list[dict[str, Any]]:
        """Lista registros normalizados de una coleccion (scan acotado).

        Args:
            collection: Coleccion a leer.
            limit: Maximo de filas (cap explicito y documentado).

        Returns:
            Lista de ``{id, text, metadata, created_at, raw}``.
        """
        _safe_ident(collection)
        try:
            rows = execute(
                self._handle,
                f"SELECT * FROM {collection} LIMIT {max(1, int(limit))}",  # nosec B608
            )
        except RuscadbError as exc:
            logger.debug("entries '%s' fallo: %s", collection, exc)
            return []
        return self._parse_rows(rows)

    def reconcile(self, collection: str | None = None) -> dict[str, Any]:
        """Reconcilia la memoria (injection, tamper y duplicados).

        Args:
            collection: Coleccion concreta; ``None`` reconcilia las colecciones
                de memoria (excluye caches y el mapa interno de rids).

        Returns:
            dict coleccion -> reporte serializable.
        """
        from .memory_reconciliation import reconcile_collection

        excluded = {"semantic_cache", "_rid_map", "agent_workspace_logs"}
        if collection:
            targets = [collection]
        else:
            targets = [name for name in self.list_collections() if name not in excluded]
        reports: dict[str, Any] = {}
        for target in targets:
            report = reconcile_collection(self, target)
            reports[target] = {
                "scanned": report.scanned,
                "quarantined": report.quarantined,
                "duplicates": report.duplicates,
                "ok": report.ok,
            }
        return reports

    def _maybe_reconcile(self) -> None:
        """Dispara la reconciliacion periodica (SSGM) cada N escrituras."""
        if self._reconcile_every <= 0 or self._readonly:
            return
        self._reconcile_counter += 1
        if self._reconcile_counter < self._reconcile_every:
            return
        self._reconcile_counter = 0
        try:
            self.reconcile()
        except Exception as exc:  # noqa: BLE001 - la reconciliacion nunca rompe writes
            logger.warning("reconciliacion periodica fallo: %s", exc)

    def get_collection_stats(self, name: str) -> dict[str, Any]:
        """Devuelve el conteo de filas y el LSN de la coleccion.

        Args:
            name: Coleccion a inspeccionar.

        Returns:
            ``{"count": int, "last_lsn": int}``.
        """
        count = 0
        try:
            rows = execute(self._handle, f"SELECT COUNT(*) as n FROM {_safe_ident(name)}")  # nosec B608
            parsed = json.loads(rows) if isinstance(rows, str) else rows
            count = int(self._unwrap_scalar(parsed[0].get("n", 0))) if parsed else 0
        except (RuscadbError, ValueError, TypeError, IndexError):
            count = 0
        return {
            "name": name,
            "item_count": count,
            "count": count,
            "schema": {},
            "last_updated": None,
            "last_lsn": self.current_lsn(),
        }

    def execute(self, sql: str) -> Any:
        """Ejecuta RQL crudo (escotilla para consultas avanzadas).

        Args:
            sql: Consulta RQL.

        Returns:
            JSON serializado del motor, o None si falla.
        """
        try:
            return execute(self._handle, sql)
        except RuscadbError as exc:
            logger.warning("execute fallo: %s", exc)
            return None

    def _cached_rows(self, sql: str, collection: str) -> Any:
        """Ejecuta una lectura RQL con cache de resultados por coleccion.

        A diferencia de ``cached_execute``, propaga ``RuscadbError`` para que
        cada llamador conserve su degradacion (``search``/``full_text_search``
        devuelven ``[]``).

        Args:
            sql: Consulta RQL de solo lectura.
            collection: Coleccion a la que pertenece el resultado.

        Returns:
            Filas crudas del motor, con la misma forma que ``execute``.

        Raises:
            RuscadbError: Si el motor falla.
        """
        if not self._query_cache_enabled:
            return execute(self._handle, sql)
        cached = self._query_cache.get(sql)
        if cached is not None:
            return cached
        rows = execute(self._handle, sql)
        self._query_cache.set(sql, rows, collection=collection)
        return rows

    def cached_execute(self, sql: str, collection: str | None = None) -> Any:
        """Ejecuta RQL con cache de resultados (Spec ruscadb-query-cache).

        Args:
            sql: Consulta RQL.
            collection: Coleccion afectada (para invalidacion).

        Returns:
            Resultado cacheado o fresco.
        """
        if not self._query_cache_enabled:
            return self.execute(sql)
        cached = self._query_cache.get(sql)
        if cached is not None:
            return cached
        result = self.execute(sql)
        self._query_cache.set(sql, result, collection=collection)
        return result

    def invalidate_cache(self, collection: str) -> int:
        """Invalida la cache de resultados para una coleccion.

        Args:
            collection: Coleccion a invalidar.

        Returns:
            Numero de entradas invalidadas.
        """
        return self._query_cache.invalidate(collection)

    def query_cache_stats(self) -> dict[str, int]:
        """Estadisticas de la cache de resultados."""
        return self._query_cache.stats()

    def _record_latency(self, operation: str, started: float) -> None:
        """Registra la latencia de una operacion medida con ``perf_counter``.

        Args:
            operation: Operacion instrumentada (``insert``, ``search``,
                ``full_text_search``).
            started: Marca de ``time.perf_counter()`` tomada al iniciar.
        """
        window = self._latency_windows.get(operation)
        if window is not None:
            window.observe((time.perf_counter() - started) * 1000.0)

    def latency_stats(self) -> dict[str, dict[str, float | int]]:
        """Percentiles de latencia por operacion en milisegundos.

        Returns:
            ``{operacion: {count, mean, p50, p95, p99, max}}`` para las
            operaciones instrumentadas.
        """
        return {op: window.stats() for op, window in self._latency_windows.items()}

    # ------------------------------------------------------------------
    # Multimodal (blob store content-addressed)
    # ------------------------------------------------------------------

    def put_blob(self, data: bytes) -> str:
        """Almacena un blob y devuelve su hash SHA-256.

        Args:
            data: Contenido binario.

        Returns:
            Hash del blob (cadena vacia si la DLL no lo soporta).
        """
        if not self._caps.get("ruscadb_put_blob"):
            return ""
        try:
            return put_blob(self._handle, data)
        except RuscadbError as exc:
            logger.warning("put_blob fallo: %s", exc)
            return ""

    def get_blob(self, blob_hash: str) -> bytes:
        """Lee un blob por su hash.

        Args:
            blob_hash: Hash devuelto por :meth:`put_blob`.

        Returns:
            Contenido binario (vacio si no existe).
        """
        if not blob_hash or not self._caps.get("ruscadb_get_blob"):
            return b""
        try:
            return get_blob(self._handle, blob_hash)
        except RuscadbError as exc:
            logger.warning("get_blob fallo: %s", exc)
            return b""

    def attach_blob(self, collection: str, logical_id: str, data: bytes) -> str:
        """Adjunta un blob a un registro actualizando su metadata.

        Args:
            collection: Coleccion destino.
            logical_id: Id logico del registro.
            data: Contenido binario.

        Returns:
            Hash del blob (cadena vacia si no se pudo).
        """
        blob_hash = self.put_blob(data)
        if not blob_hash:
            return ""
        rid = self._find_rid(collection, logical_id)
        if not rid:
            return blob_hash
        record = self.get_record(collection, rid)
        if not record:
            return blob_hash
        meta = self._record_metadata(record)
        meta["blob_hash"] = blob_hash
        meta["_rid"] = rid
        try:
            update_record(
                self._handle,
                collection,
                rid,
                {"metadata": json.dumps(meta, **_JSON_COMPACT)},
            )
            self._commit()
            self.invalidate_cache(collection)
        except RuscadbError as exc:
            logger.warning("attach_blob fallo: %s", exc)
        return blob_hash

    def gc_blobs(self) -> int:
        """Purga blobs sin referencias vivas.

        Returns:
            Numero de blobs eliminados.
        """
        if not self._caps.get("ruscadb_gc_blobs"):
            return 0
        try:
            return gc_blobs(self._handle)
        except RuscadbError as exc:
            logger.warning("gc_blobs fallo: %s", exc)
            return 0

    def _record_metadata(self, record: dict[str, Any]) -> dict[str, Any]:
        """Extrae la metadata de un registro crudo del motor.

        Args:
            record: Registro devuelto por :meth:`get_record`.

        Returns:
            Metadata como dict.
        """
        scalars = record.get("scalars") or {}
        meta_raw = self._unwrap_scalar(scalars.get("metadata"))
        if isinstance(meta_raw, str):
            try:
                return json.loads(meta_raw)
            except json.JSONDecodeError:
                return {"raw": meta_raw}
        return meta_raw if isinstance(meta_raw, dict) else {}

    # ------------------------------------------------------------------
    # Operacional
    # ------------------------------------------------------------------

    def integrity(self) -> dict[str, Any]:
        """Ejecuta la verificacion de integridad del motor."""
        if not self._caps.get("ruscadb_integrity_check"):
            return {"available": False}
        try:
            return integrity_check(self._handle)
        except RuscadbError as exc:
            logger.warning("integrity_check fallo: %s", exc)
            return {"available": False, "error": str(exc)}

    def backup(self, destination: str) -> int:
        """Crea un backup online de la base.

        Args:
            destination: Directorio destino.

        Returns:
            Numero de archivos copiados.
        """
        if not self._caps.get("ruscadb_backup"):
            return 0
        try:
            return rdb_backup(self._handle, destination)
        except RuscadbError as exc:
            logger.warning("backup fallo: %s", exc)
            return 0

    def current_lsn(self) -> int:
        """Devuelve el LSN del ultimo commit."""
        if not self._caps.get("ruscadb_last_lsn"):
            return 0
        try:
            return last_lsn(self._handle)
        except RuscadbError:
            return 0

    def explain(self, sql: str) -> list[str]:
        """Devuelve el plan de ejecucion de una consulta RQL.

        Args:
            sql: Consulta a inspeccionar.

        Returns:
            Lineas del plan.
        """
        if not self._caps.get("ruscadb_explain"):
            return []
        try:
            return explain(self._handle, sql)
        except RuscadbError as exc:
            logger.warning("explain fallo: %s", exc)
            return []

    def delete_collection(self, name: str) -> None:
        """Borra logicamente todas las filas de una coleccion.

        Args:
            name: Coleccion a vaciar.
        """
        try:
            execute(self._handle, f"DELETE FROM {_safe_ident(name)}")  # nosec B608
            self._commit()
        except RuscadbError as exc:
            logger.debug("delete_collection '%s' fallo: %s", name, exc)
        self._collections.discard(name)
        self.invalidate_cache(name)

    def clear(self) -> None:
        """Vacia todas las colecciones visibles y el mapeo interno."""
        for collection in list(self.list_collections()):
            self.delete_collection(collection)
        try:
            execute(self._handle, "DELETE FROM _rid_map")
            self._commit()
        except RuscadbError:
            pass
        if not self._readonly:
            self._ensure_collections()

    def rerank(
        self, collection: str, query: str, candidates: list[dict[str, Any]], top_k: int = 5
    ) -> list[dict[str, Any]]:
        """Rerankea candidatos con ColBERT-style MaxSim (Spec ruscadb-colbert-rerank).

        Args:
            collection: Coleccion origen (informativa).
            query: Consulta.
            candidates: Candidatos a rerankear.
            top_k: Numero de resultados.

        Returns:
            Lista rerankeada.
        """
        from .colbert_rerank import rerank as _rerank

        return _rerank(query, candidates, top_k=top_k)

    def _rid_map_pairs(self, collection: str, limit: int) -> dict[str, str]:
        """Lee el mapeo ULID -> id logico de una coleccion en una consulta.

        Args:
            collection: Coleccion origen.
            limit: Maximo de filas.

        Returns:
            Mapa ULID -> id logico.

        Raises:
            RuscadbError: Si la consulta del mapeo interno falla.
        """
        rows = execute(
            self._handle,
            "SELECT id, rid FROM _rid_map "  # nosec B608
            f"WHERE collection = '{_escape_literal(collection)}' LIMIT {int(limit)}",
        )
        parsed = json.loads(rows) if isinstance(rows, str) else rows
        pairs: dict[str, str] = {}
        for row in parsed or []:
            rid = self._unwrap_scalar(row.get("rid"))
            logical = self._unwrap_scalar(row.get("id"))
            if rid:
                pairs[str(rid)] = str(logical or rid)
        return pairs

    @staticmethod
    def _out_edge_targets(record: dict[str, Any]) -> list[str]:
        """ULIDs destino de ``record['edges']['out']``.

        Args:
            record: Registro crudo de ``get_record``.

        Returns:
            Lista de ULIDs destino (ignora aristas sin ``node``).
        """
        edges = (record.get("edges") or {}).get("out") or []
        targets: list[str] = []
        for edge in edges:
            target = edge.get("node") if isinstance(edge, dict) else None
            if isinstance(target, str) and target:
                targets.append(target)
        return targets

    def _graph_adjacency(self, collection: str, limit: int) -> dict[str, list[str]]:
        """Construye la adyacencia real del grafo de una coleccion.

        Las aristas se piden registro a registro porque ni ``SELECT *`` ni
        ``TRAVERSE edges`` exponen la columna ``edges`` (solo ``get_record``).

        Args:
            collection: Coleccion origen.
            limit: Maximo de nodos escaneados (acota el coste FFI).

        Returns:
            Mapa id logico -> lista de ids destino (ULID si no esta mapeado).

        Raises:
            RuscadbError: Si la consulta del mapeo interno falla.
        """
        rid_to_logical = self._rid_map_pairs(collection, limit)
        adj: dict[str, list[str]] = {node: [] for node in rid_to_logical.values()}
        for rid, logical in rid_to_logical.items():
            record = self.get_record(collection, rid)
            if not record:
                continue
            for target in self._out_edge_targets(record):
                adj[logical].append(rid_to_logical.get(target, target))
        return adj

    def graph_stats(self, collection: str, limit: int = _GRAPH_STATS_LIMIT) -> dict[str, float]:
        """Calcula PageRank sobre las aristas reales del grafo (Spec ruscadb-graph-algorithms).

        Args:
            collection: Coleccion origen.
            limit: Maximo de nodos escaneados (acota el coste FFI).

        Returns:
            Mapa id logico -> score PageRank. Vacio si la coleccion no tiene
            aristas o si el motor falla (el fallo se registra como warning).
        """
        from .graph_algorithms import pagerank

        tope = max(1, int(limit))
        try:
            adj = self._graph_adjacency(collection, tope)
        except RuscadbError as exc:
            logger.warning("graph_stats en '%s' fallo: %s", collection, exc)
            return {}
        if not any(adj.values()):
            return {}
        if len(adj) >= tope:
            logger.warning("graph_stats '%s': analisis parcial (tope de %d nodos)", collection, tope)
        return pagerank(adj)

    def prepare(self, sql: str) -> str:
        """Registra un SQL en el cache de prepared statements.

        Args:
            sql: Consulta RQL.

        Returns:
            Clave canonica.
        """
        from .prepared_statements import PreparedStatementCache

        cache = getattr(self, "_prepared_cache", None)
        if cache is None:
            cache = PreparedStatementCache()
            self._prepared_cache = cache
        return cache.put(sql)

    def ts_bucket_sql(self, bucket_sec: int, agg: str = "COUNT(*)") -> str:
        """Genera RQL de time_bucket (Spec ruscadb-timeseries)."""
        from .timeseries_helpers import time_bucket_sql

        return time_bucket_sql(self._first_collection(), bucket_sec, agg=agg)

    def _first_collection(self) -> str:
        cols = self.list_collections()
        return cols[0] if cols else "memory"

    def execute_at(self, sql: str, snapshot_tx_id: int = 0) -> list[Any]:
        """Ejecuta RQL en un snapshot historico (time travel, SPEC-0129).

        Args:
            sql: Consulta RQL.
            snapshot_tx_id: TxId (LSN); 0 = actual.

        Returns:
            Filas visibles en ese snapshot.
        """
        from .ruscadb import execute_at as _execute_at

        try:
            return _execute_at(self._handle, sql, snapshot_tx_id)
        except RuscadbError as exc:
            logger.warning("execute_at fallo: %s", exc)
            return []

    @classmethod
    def open_encrypted_store(
        cls,
        db_path: str,
        passphrase: str,
        *,
        blob_path: str | None = None,
        pool_capacity: int | None = None,
    ) -> RuscaDBStore:
        """Abre (o crea) un store cifrado con passphrase (Argon2id + AEAD).

        Reutiliza la inicializacion completa del store (governance, tuning,
        telemetria) sobre ``ruscadb_open_encrypted``; antes se construia con
        ``__new__`` y un subconjunto de atributos, lo que rompia cualquier
        operacion (``AttributeError: _index_governance``).

        Args:
            db_path: Ruta de la base cifrada.
            passphrase: Secreto del usuario (nunca se persiste).
            blob_path: Directorio de blobs (None = hermano de la base).
            pool_capacity: Marcos del buffer pool (None = default del entorno).

        Returns:
            Instancia de RuscaDBStore sobre el handle cifrado.

        Raises:
            RuscadbError: Si la passphrase es incorrecta o el archivo no es una
                base cifrada valida.
        """
        from .ruscadb import open_encrypted as _open_encrypted

        store = cls.__new__(cls)
        store._init_paths(str(db_path), False, blob_path, False)
        store._init_governance(None, None, None, 0, None)
        store._init_tuning(None, False)
        store._init_pool(pool_capacity, None)
        store._init_telemetry()
        store._handle = _open_encrypted(str(db_path), passphrase, pool_capacity=store._pool_capacity)
        store._ensure_collections()
        return store

    def fts_search_mode(
        self, collection: str, query: str, mode: str = "exact", top_k: int = 10
    ) -> list[dict[str, Any]]:
        """FTS con modo (exact/phrase/fuzzy) — Spec ruscadb-fts-advanced.

        Fuzzy se resuelve client-side (Levenshtein) porque RQL no expone
        MATCH ... FUZZY todavia (SPEC-0117 marca integracion futura).

        Args:
            collection: Coleccion.
            query: Texto.
            mode: 'exact', 'fuzzy', 'phrase'.
            top_k: Limite.

        Returns:
            Resultados normalizados.
        """
        if mode == "phrase":
            q = '"' + query + '"'
            try:
                rows = execute(
                    self._handle,
                    f"SELECT * FROM {_safe_ident(collection)} WHERE MATCH({self._text_column(collection)}, '{_escape_literal(q)}')",
                )  # nosec B608: identificador validado y literal escapado
            except RuscadbError as exc:
                logger.warning("fts_search_mode fallo: %s", exc)
                return []
            out = self._parse_rows(rows)
            for rank, item in enumerate(out):
                item["score"] = 1.0 / (rank + 1)
            return out[:top_k]

        if mode == "fuzzy":
            # client-side: scan all rows, filter by edit distance <= 2
            try:
                rows = execute(self._handle, f"SELECT * FROM {_safe_ident(collection)}")  # nosec B608: identificador validado
            except RuscadbError as exc:
                logger.warning("fts_search_mode fallo: %s", exc)
                return []
            parsed = self._parse_rows(rows)
            q_tokens = query.lower().split()
            filtered = []
            for item in parsed:
                text = (item.get("text") or "").lower()
                if any(self._edit_distance(qt, wt) <= 2 for qt in q_tokens for wt in text.split()):
                    filtered.append(item)
            for rank, item in enumerate(filtered):
                item["score"] = 1.0 / (rank + 1)
            return filtered[:top_k]

        # exact
        return self.full_text_search(collection, query, top_k=top_k)

    @staticmethod
    def _edit_distance(a: str, b: str) -> int:
        """Distancia de Levenshtein entre dos strings."""
        if a == b:
            return 0
        if not a:
            return len(b)
        if not b:
            return len(a)
        prev = list(range(len(b) + 1))
        for i, ca in enumerate(a, 1):
            cur = [i]
            for j, cb in enumerate(b, 1):
                cost = 0 if ca == cb else 1
                cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost))
            prev = cur
        return prev[-1]

    def semantic_cache_get(self, key: str) -> Any:
        """Consulta el cache semantico persistente de RuscaDB.

        Implementa la lectura del Spec ``ruscadb-semantic-cache``: la clave se
        resolvio en ``id`` y el valor viaja serializado en ``text`` con
        metadatos de TTL. Contabiliza hit/miss/expirados para ``metrics``.

        Args:
            key: Clave de cache.

        Returns:
            Valor cacheado o None si no existe o expiro.
        """
        stored = self.semantic_cache_get_meta(key)
        return None if stored is None else stored[0]

    def semantic_cache_get_meta(self, key: str) -> tuple[Any, dict[str, Any]] | None:
        """Como :meth:`semantic_cache_get` pero devuelve tambien la metadata.

        Args:
            key: Clave de cache.

        Returns:
            ``(valor, metadata)`` o ``None`` si no existe o expiro.
        """
        stored = self._semantic_cache_row(key)
        if stored is None:
            return None
        value, meta = stored
        ttl = meta.get("ttl_sec")
        cached_at = meta.get("cached_at")
        if isinstance(ttl, (int, float)) and ttl > 0:
            age = self._age_days(cached_at, _dt.datetime.now(_dt.UTC))
            # Fail-closed: si el TTL es exigible y no se puede datar la
            # entrada, se trata como expirada (nunca servir contenido obsoleto).
            if age is None or age * 86400.0 > float(ttl):
                self._cache_expired += 1
                self._cache_misses += 1
                return None
        self._cache_hits += 1
        return value, meta

    def _semantic_cache_row(self, key: str) -> tuple[Any, dict[str, Any]] | None:
        """Lee la fila cruda del cache semantico.

        Args:
            key: Clave de cache.

        Returns:
            ``(valor, metadatos)`` o ``None`` si no existe.
        """
        sql = (
            "SELECT * FROM semantic_cache "  # nosec B608
            f"WHERE id = '{_escape_literal(key)}' LIMIT 1"
        )
        try:
            rows = execute(self._handle, sql)
            parsed = json.loads(rows) if isinstance(rows, str) else rows
        except (RuscadbError, ValueError, TypeError) as exc:
            logger.debug("semantic_cache_get fallo: %s", exc)
            return None
        if not parsed:
            self._cache_misses += 1
            return None
        row = parsed[0]
        meta = self._unwrap_scalar(row.get("metadata"))
        if isinstance(meta, str):
            try:
                meta = json.loads(meta)
            except json.JSONDecodeError:
                meta = {}
        if not isinstance(meta, dict):
            meta = {}
        raw = self._unwrap_scalar(row.get("text"))
        try:
            value = json.loads(raw) if isinstance(raw, str) else raw
        except json.JSONDecodeError:
            value = raw
        return value, meta

    def semantic_cache_set(
        self,
        key: str,
        value: Any,
        ttl_sec: float | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> bool:
        """Guarda un valor en el cache semantico persistente (upsert).

        Args:
            key: Clave de cache (identificador de la entrada).
            value: Valor serializable a JSON.
            ttl_sec: TTL opcional en segundos; ``None`` = sin expiracion.
            metadata: Metadatos extra (p. ej. ``dataset_version``/``verified``)
                que la invalidacion por version necesita leer.

        Returns:
            True si la escritura se confirmo; False si el motor la rechazo.
        """
        if not isinstance(key, str) or not key.strip():
            raise ValueError("semantic_cache_set: key vacia o no-str")
        payload = json.dumps(value, ensure_ascii=False, default=str)
        meta: dict[str, Any] = {
            "cached_at": _dt.datetime.now(_dt.UTC).isoformat(),
            "ttl_sec": ttl_sec,
        }
        if metadata:
            meta.update({str(k): v for k, v in metadata.items()})
        try:
            execute(
                self._handle,
                "DELETE FROM semantic_cache "  # nosec B608
                f"WHERE id = '{_escape_literal(key)}'",
            )
            self._insert_row(
                "semantic_cache",
                {
                    "scalars": {
                        "id": key,
                        "text": payload,
                        "metadata": json.dumps(meta, **_JSON_COMPACT),
                        "created_at": meta["cached_at"],
                        "source": "cache",
                        "trust_tier": "derived",
                        "session_id": "",
                        "derived_from": "",
                        "write_gate_verdict": "allowed",
                    }
                },
            )
            self._commit()
        except (RuscadbError, ValueError) as exc:
            logger.warning("semantic_cache_set fallo: %s", exc)
            return False
        self._cache_sets += 1
        self.invalidate_cache("semantic_cache")
        return True

    def semantic_cache_clear(self) -> bool:
        """Vacia el cache semantico persistente.

        Returns:
            True si el motor confirmo el borrado; False si fallo (sin fingir
            exito).
        """
        try:
            execute(self._handle, "DELETE FROM semantic_cache")  # nosec B608
            self._commit()
        except (RuscadbError, ValueError) as exc:
            logger.warning("semantic_cache_clear fallo: %s", exc)
            return False
        self.invalidate_cache("semantic_cache")
        return True

    def semantic_cache_metrics(self) -> dict[str, Any]:
        """Metricas de acierto del cache semantico.

        Returns:
            ``{hits, misses, expired, sets, hit_rate}`` con ``hit_rate`` en
            ``[0.0, 1.0]`` (0.0 si aun no hubo lecturas).
        """
        lookups = self._cache_hits + self._cache_misses
        return {
            "hits": self._cache_hits,
            "misses": self._cache_misses,
            "expired": self._cache_expired,
            "sets": self._cache_sets,
            "hit_rate": (self._cache_hits / lookups) if lookups else 0.0,
        }

    def semantic_cache_delete(self, key: str) -> bool:
        """Elimina una entrada concreta del cache semantico persistente.

        Borra la fila persistente (``id = key``) y la fila vectorial homonima
        (``metadata.prompt_hash == key``) para que la ruta de similitud no
        sirva una entrada eliminada.

        Args:
            key: Clave a eliminar.

        Returns:
            True si el motor confirmo el borrado; False en caso contrario.
        """
        vector_ids = [
            str(item["id"])
            for item in self.semantic_cache_entries()
            if item.get("id") and (item.get("metadata") or {}).get("prompt_hash") == key
        ]
        return self._semantic_cache_delete_rows([key], vector_ids)

    def semantic_cache_delete_many(self, keys: list[str]) -> int:
        """Elimina varias entradas del cache con un solo escaneo.

        Args:
            keys: Claves persistentes a eliminar.

        Returns:
            Numero de claves procesadas (0 si la operacion fallo).
        """
        unique = [key for key in dict.fromkeys(keys) if key]
        if not unique:
            return 0
        wanted = set(unique)
        entries = self.semantic_cache_entries()
        vector_ids = [
            str(item["id"])
            for item in entries
            if item.get("id") and (item.get("metadata") or {}).get("prompt_hash") in wanted
        ]
        ok = self._semantic_cache_delete_rows(unique, vector_ids)
        return len(unique) if ok else 0

    def _semantic_cache_delete_rows(self, keys: list[str], vector_ids: list[str]) -> bool:
        """Borra filas del cache (persistentes y vectoriales) y confirma.

        Args:
            keys: Claves persistentes (columna ``id``).
            vector_ids: Ids logicos de filas vectoriales a borrar.

        Returns:
            True si todas las sentencias se ejecutaron sin error.
        """
        ok = True
        for key in keys:
            try:
                execute(
                    self._handle,
                    "DELETE FROM semantic_cache "  # nosec B608
                    f"WHERE id = '{_escape_literal(key)}'",
                )
            except (RuscadbError, ValueError) as exc:
                logger.warning("semantic_cache_delete '%s' fallo: %s", key, exc)
                ok = False
        if vector_ids:
            self.delete("semantic_cache", vector_ids)
        self._commit()
        self.invalidate_cache("semantic_cache")
        return ok

    def semantic_cache_entries(self, limit: int = 10000) -> list[dict[str, Any]]:
        """Lista las entradas del cache semantico con sus metadatos.

        Args:
            limit: Maximo de entradas a devolver (cap explicito y documentado;
                el cache se purga periodicamente para no superarlo).

        Returns:
            Lista de ``{id, text, metadata, created_at}``.
        """
        sql = (
            "SELECT * FROM semantic_cache "  # nosec B608
            f"LIMIT {max(1, int(limit))}"
        )
        try:
            rows = execute(self._handle, sql)
        except RuscadbError as exc:
            logger.debug("semantic_cache_entries fallo: %s", exc)
            return []
        return self._parse_rows(rows)

    def semantic_cache_purge_expired(self, default_ttl: float | None = None) -> int:
        """Purga entradas expiradas del cache semantico persistente.

        Un solo escaneo; despues borra en lote (sin re-escanear la tabla por
        cada expirada, que hacia la purga O(n²)).

        Args:
            default_ttl: TTL a aplicar cuando la entrada no lo declara.

        Returns:
            Numero de entradas eliminadas (0 si la operacion fallo).
        """
        now = _dt.datetime.now(_dt.UTC)
        entries = self.semantic_cache_entries()
        expired_keys: list[str] = []
        for item in entries:
            meta = item.get("metadata") or {}
            ttl = meta.get("ttl_sec", default_ttl)
            if not isinstance(ttl, (int, float)) or ttl <= 0:
                continue
            age = self._age_days(meta.get("cached_at") or item.get("created_at"), now)
            key = str(item.get("id") or "")
            if key and (age is None or age * 86400.0 > float(ttl)):
                expired_keys.append(key)
        if not expired_keys:
            return 0
        expired = set(expired_keys)
        vector_ids = [
            str(item["id"])
            for item in entries
            if item.get("id")
            and (item.get("metadata") or {}).get("prompt_hash") in expired
            and str(item["id"]) not in expired
        ]
        ok = self._semantic_cache_delete_rows(expired_keys, vector_ids)
        return len(expired_keys) if ok else 0

    def adaptive_search(self, query: str, top_k: int = 5, collection: str = "memory") -> list[Any]:
        """Retrieval adaptativo (arXiv:2403.14403) sobre este store.

        Args:
            query: Consulta de texto.
            top_k: Numero de resultados.
            collection: Coleccion.

        Returns:
            Lista de resultados ordenados.
        """
        try:
            from .adaptive_retriever import AdaptiveRetriever

            ar = AdaptiveRetriever.from_store(self, collection=collection)
            return ar.retrieve(query, top_k=top_k)
        except Exception as exc:  # noqa: BLE001
            logger.warning("adaptive_search fallo: %s", exc)
            return []

    def _keyword_score(self, text: str, query: str) -> float:
        """Score lexical simple (compatibilidad con LanceVectorStore).

        Args:
            text: Texto donde buscar.
            query: Termino buscado.

        Returns:
            Ocurrencias del termino en el texto.
        """
        if not text or not query:
            return 0.0
        return float(text.lower().count(query.lower()))

    def _commit(self) -> None:
        """Confirma los cambios pendientes (WAL-first)."""
        handle = getattr(self, "_handle", None)
        if handle is None:
            return
        try:
            commit(handle)
        except RuscadbError as exc:
            logger.debug("commit fallo: %s", exc)

    def close(self) -> None:
        """Confirma y cierra el handle del motor (idempotente).

        Marca ``_handle = None`` tras cerrar para que ``__del__`` no vuelva a
        cerrar un indice de handle ya reciclado por otra instancia (doble
        close silencioso que invalidaba stores nuevos en tests/GC).
        """
        handle = getattr(self, "_handle", None)
        if handle is None:
            return
        with _OPEN_LOCK:
            self._commit()
            try:
                close(handle)
            except RuscadbError as exc:
                logger.debug("close fallo: %s", exc)
            finally:
                self._handle = None

    def __del__(self) -> None:
        """Libera el handle (y el lock) si no se cerro explicitamente."""
        try:
            if getattr(self, "_handle", None) is not None:
                self.close()
        except Exception:  # noqa: BLE001, S110
            pass

    @classmethod
    def from_config(cls, config: Any = None) -> RuscaDBStore:
        """Construye el store desde un MemoryConfig.

        Args:
            config: MemoryConfig opcional.

        Returns:
            Instancia configurada.
        """
        return cls(config=config)
