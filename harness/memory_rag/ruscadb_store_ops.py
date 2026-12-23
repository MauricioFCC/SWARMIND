"""Operaciones de coleccion, cache, blobs y administracion de RuscaDBStore (mixin SP-18)."""

from __future__ import annotations

import json
import time
from typing import Any, cast

from .ruscadb import (
    RuscadbError,
    execute,
    explain,
    gc_blobs,
    get_blob,
    integrity_check,
    last_lsn,
    put_blob,
    update_record,
)
from .ruscadb import backup as rdb_backup
from .ruscadb_store_shared import _JSON_COMPACT, _safe_ident, logger


class _OpsMixin:
    """Operaciones de coleccion, cache, blobs y administracion de RuscaDBStore (mixin SP-18)."""

    _handle: Any
    _caps: Any
    _readonly: Any
    _reconcile_every: Any
    _reconcile_counter: Any
    _query_cache: Any
    _query_cache_enabled: Any
    _latency_windows: Any
    _collections: Any
    _parse_rows: Any
    _unwrap_scalar: Any
    _find_rid: Any
    _commit: Any
    _ensure_collections: Any
    get_record: Any
    list_collections: Any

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
        return cast(list[dict[str, Any]], self._parse_rows(rows))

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
        return cast(int, self._query_cache.invalidate(collection))

    def query_cache_stats(self) -> dict[str, int]:
        """Estadisticas de la cache de resultados."""
        return cast(dict[str, int], self._query_cache.stats())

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
        self._update_blob_metadata(collection, rid, meta)
        return blob_hash

    def _update_blob_metadata(
        self, collection: str, rid: str, meta: dict[str, Any],
    ) -> None:
        """Persiste la metadata con blob_hash y commitea el cambio.

        Args:
            collection: Coleccion destino.
            rid: RecordId fisico del registro.
            meta: Metadata actualizada del registro.
        """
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
                return cast(dict[str, Any], json.loads(meta_raw))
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
        except RuscadbError as exc:
            logger.debug(
                "WHAT: no se pudo limpiar _rid_map; WHY: %s; WHERE: RuscaDBStore.clear()",
                exc,
            )
        if not self._readonly:
            self._ensure_collections()
