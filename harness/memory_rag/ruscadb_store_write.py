"""Ruta de escritura de RuscaDBStore: insert y gobernanza de columnas (mixin SP-18)."""

from __future__ import annotations

import datetime as _dt
import json
import time
import uuid
from typing import Any

import numpy as np

from .ruscadb import (
    RC_DOMAIN_ERROR,
    RuscadbError,
    insert_record,
    last_inserted_id,
)
from .ruscadb_operations import alter_table_add_column
from .ruscadb_store_shared import (
    _GOVERNANCE_COLUMNS,
    _JSON_COMPACT,
    _looks_like_injection,
    _safe_ident,
    logger,
)


class _WriteMixin:
    """Ruta de escritura de RuscaDBStore: insert y gobernanza de columnas (mixin SP-18)."""

    _handle: Any
    _caps: Any
    _governance_ready: Any
    _legacy_tables: Any
    _index_governance: Any
    _apply_write_gate: Any
    _looks_like_ulid: Any
    _find_rid: Any
    _map_rid: Any
    list_collections: Any
    create_collection: Any
    _text_column: Any
    _commit: Any
    invalidate_cache: Any
    _maybe_reconcile: Any
    _record_latency: Any
    _index: Any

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

    @staticmethod
    def _normalize_vectors(vectors: Any) -> np.ndarray:
        """Convierte ``vectors`` a matriz 2D float32 (vector unico => 1 fila)."""
        arr = np.asarray(vectors, dtype=np.float32)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        return arr

    def _prepare_row_meta(
        self, collection: str, metadata: list[dict[str, Any]], i: int,
        texts: list[str] | None,
    ) -> tuple[dict[str, Any], str]:
        """Normaliza metadata de una fila: write gate, texto y provenance."""
        meta = dict(metadata[i]) if i < len(metadata) else {}
        meta = self._apply_write_gate(collection, meta)
        text = texts[i] if texts and i < len(texts) else self._derive_text(meta)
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
        return meta, text

    def _row_edges(
        self, collection: str,
        edges: list[list[dict[str, str]]] | None, i: int,
    ) -> list[dict[str, str]]:
        """Devuelve las aristas resueltas de la fila ``i`` (vacio si no hay)."""
        edges_row = edges[i] if edges and i < len(edges) and edges[i] else []
        return self._resolve_insert_edges(collection, edges_row) if edges_row else []

    def _resolve_insert_edges(
        self, collection: str, edges_row: list[dict[str, str]]
    ) -> list[dict[str, str]]:
        """Resuelve targets de aristas de una fila (ULID o rid logico)."""
        resolved: list[dict[str, str]] = []
        for edge in edges_row:
            target = str(edge.get("target", ""))
            if target and not self._looks_like_ulid(target):
                target = self._find_rid(collection, target) or target
            resolved.append({"label": str(edge.get("label", "link")), "target": target})
        return resolved

    def _build_insert_record(
        self, rid: str, meta: dict[str, Any], text: str, now: str,
        column: str, vector: list[float], resolved_edges: list[dict[str, str]],
    ) -> dict[str, Any]:
        """Construye el record (scalars, vector, vector_meta y edges) de una fila."""
        scalars: dict[str, Any] = {
            "id": rid,
            "metadata": json.dumps(meta, **_JSON_COMPACT),
            "created_at": now,
        }
        scalars.update(self._governance_scalars(meta))
        if column == "text":
            scalars["text"] = text
        record: dict[str, Any] = {
            "scalars": scalars,
            "vector": vector,
            "vector_meta": {"model_id": "swarmind", "dim": len(vector), "metric": "L2"},
        }
        if resolved_edges:
            record["edges"] = resolved_edges
        return record

    def _persist_row(
        self, collection: str, rid: str, record: dict[str, Any],
        ids: list[str], failures: list[str], i: int,
    ) -> None:
        """Inserta la fila, mapea el rid y registra exito o fallo."""
        try:
            rid_rusca = self._insert_row(collection, record)
            if rid_rusca:
                self._map_rid(collection, rid, rid_rusca)
            ids.append(rid)
        except RuscadbError as exc:
            failures.append(f"fila {i} ({rid}): {exc}")
            logger.debug("insert en '%s' fallo: %s", collection, exc)

    def _raise_insert_failures(
        self, collection: str, failures: list[str], total: int
    ) -> None:
        """Loguea y lanza si alguna fila no persistio (WHAT/WHY/WHERE)."""
        if not failures:
            return
        logger.warning(
            "insert en '%s': %d/%d filas no persistieron",
            collection, len(failures), total,
        )
        raise RuscadbError(
            RC_DOMAIN_ERROR,
            f"WHAT: {len(failures)}/{total} inserts fallaron en '{collection}'"
            f"WHY: el motor rechazo filas (p. ej. buffer pool lleno) y no se"
            f" devuelven ids de filas no persistidas"
            f"WHERE: RuscaDBStore.insert(); primer fallo: {failures[0]}",
        )

    def insert(
        self, collection: str, vectors: Any, metadata: list[dict[str, Any]],
        now: str | None = None, edges: list[list[dict[str, str]]] | None = None,
        texts: list[str] | None = None,
    ) -> list[str]:
        """Inserta vectores + metadata (+ aristas) en una sola transaccion."""
        started = time.perf_counter()
        _safe_ident(collection)
        if collection not in self.list_collections():
            self.create_collection(collection)
        column = self._text_column(collection)
        now = now or _dt.datetime.now(_dt.UTC).isoformat()
        ids: list[str] = []
        failures: list[str] = []
        arr = self._normalize_vectors(vectors)
        total = arr.shape[0]
        for i in range(total):
            rid = str(uuid.uuid4())
            meta, text = self._prepare_row_meta(collection, metadata, i, texts)
            record = self._build_insert_record(
                rid, meta, text, now, column, arr[i].tolist(),
                self._row_edges(collection, edges, i),
            )
            self._persist_row(collection, rid, record, ids, failures, i)
        self._commit()
        self.invalidate_cache(collection)
        self._maybe_reconcile()
        self._record_latency("insert", started)
        self._raise_insert_failures(collection, failures, total)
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
