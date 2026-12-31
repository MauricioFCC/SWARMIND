"""Ciclo de vida del catalogo: insercion, versionado, historial y borrado.

WHAT: mixin de ``KnowledgeCatalog`` y helpers puros para provenance temporal
(``created_at``, ``updated_at``, ``history`` con ``valid_from`` y
``superseded_at``) alineado con Zep y LongMemEval (knowledge updates).
WHERE: ``harness/memory_rag/knowledge_catalog_lifecycle.py``.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import numpy as np

from harness.memory_rag.knowledge_catalog_types import CatalogEntry, catalog_text


def utc_now() -> str:
    """Instante UTC ISO-8601 usado como marca temporal del indice."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def snapshot_revision(previo: dict[str, Any], now: str) -> dict[str, Any]:
    """Snapshot auditable de la version previa reemplazada por una nueva."""
    meta = previo.get("metadata") or {}
    return {
        "version": int(previo.get("version", 0) or 0),
        "content_hash": str(previo.get("content_hash", "")),
        "title": str(meta.get("title", "")),
        "url": str(meta.get("url", "")),
        "status": str(meta.get("status", "")),
        "retrieved_at": str(meta.get("retrieved_at", "")),
        "valid_from": str(previo.get("updated_at") or previo.get("created_at") or ""),
        "superseded_at": now,
    }


def new_index_entry(
    row_id: str, huella: str, meta: dict[str, Any], now: str
) -> dict[str, Any]:
    """Construye la entrada inicial del indice con marcas temporales."""
    return {
        "row_id": row_id,
        "content_hash": huella,
        "version": 1,
        "metadata": meta,
        "created_at": now,
        "updated_at": now,
        "history": [],
    }


def refresh_index_entry(
    previo: dict[str, Any], row_id: str, meta: dict[str, Any], now: str
) -> None:
    """Actualiza metadata/row_id conservando version e historial."""
    previo.update(
        {
            "row_id": row_id,
            "metadata": meta,
            "created_at": str(previo.get("created_at") or now),
            "updated_at": now,
        }
    )


def replace_index_entry(
    previo: dict[str, Any],
    row_id: str,
    huella: str,
    meta: dict[str, Any],
    now: str,
) -> dict[str, Any]:
    """Construye entrada versionada con historial de supersesion."""
    historia = list(previo.get("history") or [])
    historia.append(snapshot_revision(previo, now))
    return {
        "row_id": row_id,
        "content_hash": huella,
        "version": int(previo.get("version", 0) or 0) + 1,
        "metadata": meta,
        "created_at": str(previo.get("created_at") or now),
        "updated_at": now,
        "history": historia,
    }


def temporal_record(
    catalog_id: str, previo: dict[str, Any] | None
) -> dict[str, Any] | None:
    """Devuelve version, timestamps y revisiones de una entrada del indice."""
    if previo is None:
        return None
    return {
        "catalog_id": catalog_id,
        "version": int(previo.get("version", 1) or 1),
        "created_at": str(previo.get("created_at", "")),
        "updated_at": str(previo.get("updated_at", "")),
        "revisions": [dict(rev) for rev in previo.get("history") or []],
    }


class CatalogLifecycleMixin:
    """Escritura, versionado, historial y borrado del catalogo."""

    _index: dict[str, Any]
    _row_to_cid: dict[str, str]
    store: Any
    collection: str
    _embed: Any
    _graph_entry: Any
    _save_index: Any
    _save_graph: Any

    def _write_row(self, entry: CatalogEntry, meta: dict[str, Any]) -> str:
        """Inserta fila nueva (vector+texto+metadata) y devuelve row_id."""
        texto = catalog_text(entry)
        vector = np.asarray(self._embed(texto), dtype=np.float32).reshape(1, -1)
        fila = self.store.insert(self.collection, vector, [meta], texts=[texto])[0]
        return str(fila)

    def _drop_row(self, previo: dict[str, Any]) -> None:
        """Borra la fila previa del store y del mapa row_id->catalog_id."""
        self.store.delete(self.collection, [str(previo["row_id"])])
        self._row_to_cid.pop(str(previo["row_id"]), None)

    def _insert_entry(
        self, cid: str, entry: CatalogEntry, huella: str,
        meta: dict[str, Any], report: dict[str, Any],
    ) -> None:
        """Inserta una entrada nueva con marcas temporales iniciales."""
        fila = self._write_row(entry, meta)
        self._index[cid] = new_index_entry(fila, huella, meta, utc_now())
        self._row_to_cid[fila] = cid
        self._graph_entry(entry)
        report["inserted"] += 1

    def _refresh_entry(
        self, cid: str, previo: dict[str, Any], entry: CatalogEntry,
        meta: dict[str, Any], report: dict[str, Any],
    ) -> None:
        """Refresca metadata conservando version e historial (mismo hash)."""
        now = utc_now()
        self._drop_row(previo)
        fila = self._write_row(entry, meta)
        refresh_index_entry(previo, fila, meta, now)
        self._row_to_cid[fila] = cid
        self._graph_entry(entry)
        report["refreshed"] += 1

    def _replace_entry(
        self, cid: str, previo: dict[str, Any], entry: CatalogEntry,
        huella: str, meta: dict[str, Any], report: dict[str, Any],
    ) -> None:
        """Reemplaza una entrada versionada y conserva su revision previa."""
        now = utc_now()
        self._drop_row(previo)
        fila = self._write_row(entry, meta)
        self._index[cid] = replace_index_entry(previo, fila, huella, meta, now)
        self._row_to_cid[fila] = cid
        self._graph_supersede(cid)
        self._graph_entry(entry)
        report["updated"] += 1

    def _graph_supersede(self, catalog_id: str) -> None:
        """Marca como vencidas las aristas salientes previas (bietemporal)."""
        graph = getattr(self, "graph", None)
        if graph is not None and hasattr(graph, "supersede_outgoing"):
            graph.supersede_outgoing(f"catalog:{catalog_id}")

    def remove(self, catalog_id: str) -> bool:
        """Elimina una entrada de store, indice y grafo (fuente obsoleta).

        Args:
            catalog_id: ID canonico de la entrada a eliminar.

        Returns:
            True si existia y se elimino; False si no estaba en el indice.
        """
        previo = self._index.get(catalog_id)
        if previo is None:
            return False
        self._drop_row(previo)
        del self._index[catalog_id]
        self._graph_entry_remove(catalog_id)
        self._save_index()
        self._save_graph()
        return True

    def _graph_entry_remove(self, catalog_id: str) -> None:
        """Elimina el nodo ``catalog:<id>`` del grafo si el grafo lo soporta."""
        graph = getattr(self, "graph", None)
        if graph is not None and hasattr(graph, "remove_node"):
            graph.remove_node(f"catalog:{catalog_id}")

    def temporal_record(self, catalog_id: str) -> dict[str, Any] | None:
        """Devuelve version, timestamps e historial de una entrada.

        Args:
            catalog_id: ID canonico de la entrada.

        Returns:
            Dict con ``catalog_id``, ``version``, ``created_at``,
            ``updated_at`` y ``revisions``; ``None`` si no existe.
        """
        return temporal_record(catalog_id, self._index.get(catalog_id))
