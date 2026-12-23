"""Actualizacion, borrado y resolucion de registros de RuscaDBStore (mixin SP-18)."""

from __future__ import annotations

import datetime as _dt
import json
from typing import Any

from .ruscadb import (
    RuscadbError,
    delete_record,
    execute,
    get_record,
    insert_record,
    update_record,
)
from .ruscadb_store_shared import _JSON_COMPACT, _escape_literal, _safe_ident, logger


class _RecordsMixin:
    """Actualizacion, borrado y resolucion de registros de RuscaDBStore (mixin SP-18)."""

    _handle: Any
    _caps: Any
    _strict_guard: Any
    _commit: Any
    invalidate_cache: Any
    _derive_text: Any
    _record_metadata: Any
    _unwrap_scalar: Any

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
            record = self._access_record(collection, str(logical_id), stamp)
            if record is not None:
                records.append(record)
        if records:
            self.update_records(collection, records)
        return len(records)

    def _access_record(
        self, collection: str, logical_id: str, stamp: str
    ) -> dict[str, Any] | None:
        """Construye el registro de acceso actualizado para un id logico.
        Args:
            collection: Coleccion de los registros.
            logical_id: Id logico (o ULID) ya convertido a str.
            stamp: Timestamp ISO a guardar en ``last_accessed``.
        Returns:
            Registro listo para ``update_records`` o None si no se resuelve.
        """
        rid = self.resolve_rid(collection, logical_id)
        if not rid and self._looks_like_ulid(logical_id):
            rid = logical_id
        if not rid:
            return None
        raw = self.get_record(collection, rid)
        if not raw:
            return None
        meta = self._record_metadata(raw)
        meta["last_accessed"] = stamp
        meta["access_count"] = int(meta.get("access_count", 0) or 0) + 1
        meta["_rid"] = rid
        scalars = raw.get("scalars") or {}
        return {
            "id": logical_id,
            "text": self._unwrap_scalar(scalars.get("text")) or "",
            "metadata": meta,
        }

    def _apply_write_gate(self, collection: str, meta: dict[str, Any]) -> dict[str, Any]:
        """Valida la metadata con ``MemoryGuard`` antes de escribir (SSGM).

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
            raise ValueError(self._strict_gate_message(collection, errors))
        logger.warning(
            "write gate: entrada en cuarentena (collection=%s, errores=%s)",
            collection,
            errors,
        )
        gated = dict(meta)
        gated["trust_tier"] = "quarantined"
        gated["guard_errors"] = errors
        return gated

    @staticmethod
    def _strict_gate_message(collection: str, errors: Any) -> str:
        """Construye el mensaje WHAT/WHY/WHERE del rechazo estricto del guard.

        Args:
            collection: Coleccion destino del write.
            errors: Errores reportados por ``MemoryGuard.validate``.

        Returns:
            Mensaje de error legible para ``ValueError``.
        """
        return (
            "RuscaDBStore.insert | WHAT=write_bloqueado | "
            f"WHY=guard_validation | WHERE=_apply_write_gate | "
            f"collection={collection!r} | errores={errors}"
        )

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
        deleted = sum(self._delete_one(collection, ident) for ident in ids)
        self._commit()
        self.invalidate_cache(collection)
        return deleted

    def _delete_one(self, collection: str, ident: str) -> int:
        """Borra un registro por ULID o por id logico.

        Args:
            collection: Coleccion destino.
            ident: Identificador logico o ULID fisico.

        Returns:
            Numero de filas borradas (0 o 1).
        """
        rid = ident
        if self._caps.get("ruscadb_delete_record"):
            if not self._looks_like_ulid(ident):
                rid = self._find_rid(collection, ident) or ""
            if rid:
                try:
                    return int(delete_record(self._handle, collection, rid))
                except RuscadbError as exc:
                    logger.debug("delete_record fallo: %s", exc)
        try:
            rows = execute(
                self._handle,
                f"DELETE FROM {collection} WHERE id = '{_escape_literal(ident)}'",  # nosec B608
            )
            return 1 if rows else 0
        except RuscadbError as exc:
            logger.warning("delete en '%s' fallo: %s", collection, exc)
            return 0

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
            rows = self._rid_lookup_rows(collection, logical_id)
            parsed = json.loads(rows) if isinstance(rows, str) else rows
            for row in parsed or []:
                rid = self._unwrap_scalar(row.get("rid"))
                if rid:
                    return str(rid)
        except (RuscadbError, json.JSONDecodeError, TypeError) as exc:
            logger.debug(
                "WHAT: busqueda de rid fallo; WHY: _rid_map ilegible o error del motor (%s); "
                "WHERE: RuscaDBStore._find_rid(collection=%s, logical_id=%s)",
                exc,
                collection,
                logical_id,
            )
        return None

    def _rid_lookup_rows(self, collection: str, logical_id: str) -> Any:
        """Ejecuta la consulta de ULID en ``_rid_map``.

        Args:
            collection: Tabla destino.
            logical_id: Id logico a resolver.

        Returns:
            Filas crudas devueltas por el motor.
        """
        return execute(
            self._handle,
            "SELECT rid FROM _rid_map "  # nosec B608
            f"WHERE id = '{_escape_literal(logical_id)}' "
            f"AND collection = '{_escape_literal(collection)}' LIMIT 1",
        )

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
