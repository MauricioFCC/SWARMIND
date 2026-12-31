"""Cache semantico persistente de RuscaDBStore (mixin SP-18)."""

from __future__ import annotations

import datetime as _dt
import json
from typing import Any, cast

from .ruscadb import RuscadbError, execute
from .ruscadb_store_shared import _JSON_COMPACT, _escape_literal, logger


class _SemanticCacheMixin:
    """Cache semantico persistente de RuscaDBStore (mixin SP-18)."""

    _handle: Any
    _age_days: Any
    _unwrap_scalar: Any
    _insert_row: Any
    _commit: Any
    _parse_rows: Any
    _cache_hits: Any
    _cache_misses: Any
    _cache_expired: Any
    _cache_sets: Any
    invalidate_cache: Any
    delete: Any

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
        return self._parse_cache_row(parsed[0])

    def _parse_cache_row(self, row: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
        """Decodifica valor y metadata de una fila del cache semantico.

        Args:
            row: Fila cruda con columnas ``metadata`` y ``text``.

        Returns:
            Tupla ``(valor, metadata)`` normalizada.
        """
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
        meta = self._build_cache_meta(ttl_sec, metadata)
        if not self._write_cache_row(key, payload, meta):
            return False
        self._cache_sets += 1
        self.invalidate_cache("semantic_cache")
        return True

    @staticmethod
    def _build_cache_meta(
        ttl_sec: float | None,
        metadata: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Construye la metadata de cache con timestamp y TTL.

        Args:
            ttl_sec: TTL en segundos o None.
            metadata: Metadatos extra del llamador.

        Returns:
            Dict de metadata listo para serializar.
        """
        meta: dict[str, Any] = {
            "cached_at": _dt.datetime.now(_dt.UTC).isoformat(),
            "ttl_sec": ttl_sec,
        }
        if metadata:
            meta.update({str(k): v for k, v in metadata.items()})
        return meta

    @staticmethod
    def _cache_row_scalars(
        key: str, payload: str, meta: dict[str, Any]
    ) -> dict[str, Any]:
        """Arma el dict ``scalars`` de la fila del cache semantico.

        Args:
            key: Clave/id de la fila.
            payload: Valor serializado en JSON.
            meta: Metadata de la entrada.

        Returns:
            Bloque ``{"scalars": {...}}`` para ``_insert_row``.
        """
        return {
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
        }

    def _write_cache_row(self, key: str, payload: str, meta: dict[str, Any]) -> bool:
        """Inserta la fila del cache (upsert) y confirma la transaccion.

        Args:
            key: Clave de cache.
            payload: Valor serializado.
            meta: Metadata de la entrada.

        Returns:
            True si la escritura se confirmo; False si el motor la rechazo.
        """
        try:
            execute(
                self._handle,
                "DELETE FROM semantic_cache "  # nosec B608
                f"WHERE id = '{_escape_literal(key)}'",
            )
            scalars = self._cache_row_scalars(key, payload, meta)
            self._insert_row("semantic_cache", scalars)
            self._commit()
        except (RuscadbError, ValueError) as exc:
            logger.warning("semantic_cache_set fallo: %s", exc)
            return False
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
        return cast(list[dict[str, Any]], self._parse_rows(rows))

    def semantic_cache_purge_expired(self, default_ttl: float | None = None) -> int:
        """Purga entradas expiradas del cache semantico persistente.

        Un solo escaneo; despues borra en lote (sin re-escanear la tabla por
        cada expirada, que hacia la purga O(nÂ²)).

        Args:
            default_ttl: TTL a aplicar cuando la entrada no lo declara.

        Returns:
            Numero de entradas eliminadas (0 si la operacion fallo).
        """
        now = _dt.datetime.now(_dt.UTC)
        entries = self.semantic_cache_entries()
        expired_keys = self._collect_expired_keys(entries, default_ttl, now)
        if not expired_keys:
            return 0
        expired = set(expired_keys)
        vector_ids = self._expired_vector_ids(entries, expired)
        ok = self._semantic_cache_delete_rows(expired_keys, vector_ids)
        return len(expired_keys) if ok else 0

    def _collect_expired_keys(
        self,
        entries: list[dict[str, Any]],
        default_ttl: float | None,
        now: _dt.datetime,
    ) -> list[str]:
        """Recolecta las claves de entradas expiradas del cache.

        Args:
            entries: Entradas listadas del cache.
            default_ttl: TTL por defecto si la entrada no declara uno.
            now: Instante actual UTC para el calculo de edad.

        Returns:
            Lista de claves expiradas.
        """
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
        return expired_keys

    @staticmethod
    def _expired_vector_ids(
        entries: list[dict[str, Any]], expired: set[str]
    ) -> list[str]:
        """Obtiene ids vectoriales asociados a claves expiradas.

        Args:
            entries: Entradas listadas del cache.
            expired: Conjunto de claves persistentes expiradas.

        Returns:
            Ids de filas vectoriales a borrar.
        """
        return [
            str(item["id"])
            for item in entries
            if item.get("id")
            and (item.get("metadata") or {}).get("prompt_hash") in expired
            and str(item["id"]) not in expired
        ]
