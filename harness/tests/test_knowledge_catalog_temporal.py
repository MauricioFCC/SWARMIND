"""Tests de provenance temporal e historial del catalogo (ciclo 11.136)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from harness.memory_rag import knowledge_catalog_lifecycle as lifecycle
from harness.memory_rag.knowledge_catalog import (
    CatalogEntry,
    EntryKind,
    EntryStatus,
    KnowledgeCatalog,
)
from harness.memory_rag.knowledge_graph import KnowledgeGraph


class FakeStore:
    """Store en memoria con la superficie que usa el catalogo."""

    def __init__(self) -> None:
        """Inicializa filas, contador de ids y borrados."""
        self.rows: dict[str, dict[str, Any]] = {}
        self._n = 0
        self.deleted: list[str] = []

    def insert(
        self,
        collection: str,
        vectors: Any,
        metadata: list[dict[str, Any]],
        now: str | None = None,
        edges: list[list[dict[str, str]]] | None = None,
        texts: list[str] | None = None,
    ) -> list[str]:
        """Inserta filas y devuelve ids ``row-N``."""
        arr = np.asarray(vectors, dtype=np.float32)
        ids: list[str] = []
        for i, meta in enumerate(metadata):
            self._n += 1
            rid = f"row-{self._n}"
            self.rows[rid] = {
                "metadata": dict(meta),
                "text": texts[i] if texts else "",
                "vector": arr[i] if arr.ndim > 1 else arr,
            }
            ids.append(rid)
        return ids

    def delete(self, collection: str, ids: list[str]) -> int:
        """Borra filas por id."""
        borrados = [rid for rid in ids if self.rows.pop(rid, None) is not None]
        self.deleted.extend(borrados)
        return len(borrados)

    def hybrid_search(self, *_args: Any, **_kwargs: Any) -> list[dict[str, Any]]:
        """Ranking vacio para tests de lifecycle."""
        return []

    def get_collection_stats(self, name: str) -> dict[str, Any]:
        """Conteo de filas como el store real."""
        return {"name": name, "count": len(self.rows)}


def _entry(**overrides: Any) -> CatalogEntry:
    """Entrada base valida con overrides por test."""
    base: dict[str, Any] = {
        "kind": EntryKind.PAPER,
        "title": "From Local to Global: A Graph RAG Approach",
        "url": "https://arxiv.org/abs/2404.16130",
        "summary": "Grafo de entidades y comunidades para preguntas globales.",
        "authors": ("Edge", "Trinh"),
        "year": 2024,
        "tags": ("graph-rag", "retrieval"),
        "concepts": ("knowledge-graph",),
        "status": EntryStatus.EVALUATED,
        "source": "arxiv",
    }
    base.update(overrides)
    return CatalogEntry(**base)


@pytest.fixture()
def catalog() -> KnowledgeCatalog:
    """Catalogo con store falso y grafo en memoria."""
    return KnowledgeCatalog(store=FakeStore(), graph=KnowledgeGraph())


def _legacy_payload(cid: str) -> dict[str, Any]:
    """Payload de indice previo sin campos temporales."""
    meta = {
        "catalog_id": cid,
        "kind": "paper",
        "title": "Vieja",
        "url": "https://arxiv.org/abs/2404.16130",
        "summary": "old",
        "status": "evaluated",
    }
    return {
        "version": 1,
        "entries": {
            cid: {"row_id": "row-1", "content_hash": "x", "version": 1, "metadata": meta}
        },
    }


class TestProvenanceTemporal:
    def test_metadata_y_export_incluyen_retrieved_at(
        self, catalog: KnowledgeCatalog, tmp_path: Path
    ) -> None:
        """AC-MT1: retrieved_at viaja en metadata y en export."""
        catalog.index([_entry(retrieved_at="2026-12-30")])

        store = catalog.store
        assert isinstance(store, FakeStore)
        fila = next(iter(store.rows.values()))
        assert fila["metadata"]["retrieved_at"] == "2026-12-30"
        destino = tmp_path / "export.json"
        catalog.export(destino)
        data = json.loads(destino.read_text(encoding="utf-8"))
        assert data["entries"][0]["retrieved_at"] == "2026-12-30"

    def test_metadata_sin_fecha_preserva_vacio(self, catalog: KnowledgeCatalog) -> None:
        """AC-MT1: entrada sin retrieved_at guarda cadena vacia."""
        catalog.index([_entry()])

        store = catalog.store
        assert isinstance(store, FakeStore)
        assert next(iter(store.rows.values()))["metadata"]["retrieved_at"] == ""

    def test_updated_guarda_revision_y_conserva_created_at(
        self, catalog: KnowledgeCatalog, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """AC-MT2: actualizar contenido versiona y conserva revision previa."""
        stamps = iter(["2026-11-01T00:00:00+00:00", "2026-12-30T00:00:00+00:00"])
        monkeypatch.setattr(lifecycle, "utc_now", lambda: next(stamps))
        cid = _entry().catalog_id
        catalog.index([_entry(retrieved_at="2026-11-01")])
        catalog.index(
            [_entry(summary="Resumen actualizado.", retrieved_at="2026-12-30")]
        )

        rec = catalog.temporal_record(cid)
        assert rec is not None
        assert rec["version"] == 2
        assert rec["created_at"] == "2026-11-01T00:00:00+00:00"
        assert rec["updated_at"] == "2026-12-30T00:00:00+00:00"
        assert len(rec["revisions"]) == 1
        rev = rec["revisions"][0]
        assert rev["version"] == 1
        assert rev["valid_from"] == "2026-11-01T00:00:00+00:00"
        assert rev["superseded_at"] == "2026-12-30T00:00:00+00:00"
        assert rev["retrieved_at"] == "2026-11-01"
        assert rev["title"] == "From Local to Global: A Graph RAG Approach"
        assert len(rev["content_hash"]) == 64

    def test_refresco_metadata_no_subre_version_ni_history(
        self, catalog: KnowledgeCatalog, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """AC-MT2: cambia solo retrieved_at -> refresca sin versionar."""
        stamps = iter(["2026-11-01T00:00:00+00:00", "2026-12-30T12:00:00+00:00"])
        monkeypatch.setattr(lifecycle, "utc_now", lambda: next(stamps))
        cid = _entry().catalog_id
        catalog.index([_entry(retrieved_at="2026-11-01")])
        aristas = catalog.graph.get_stats()["edges"]
        report = catalog.index([_entry(retrieved_at="2026-12-30")])

        assert report["refreshed"] == 1
        assert report["updated"] == 0
        assert catalog.graph.get_stats()["edges"] == aristas
        rec = catalog.temporal_record(cid)
        assert rec is not None
        assert rec["version"] == 1
        assert rec["revisions"] == []
        assert rec["updated_at"] == "2026-12-30T12:00:00+00:00"
        store = catalog.store
        assert isinstance(store, FakeStore)
        assert len(store.rows) == 1
        assert next(iter(store.rows.values()))["metadata"]["retrieved_at"] == "2026-12-30"

    def test_reingesta_igual_reporta_skipped(self, catalog: KnowledgeCatalog) -> None:
        """AC-MT2: mismo contenido y metadata -> skipped sin refresco."""
        catalog.index([_entry(retrieved_at="2026-11-01")])
        report = catalog.index([_entry(retrieved_at="2026-11-01")])

        assert report["skipped"] == 1
        assert report["refreshed"] == 0

    def test_temporal_record_inexistente_es_none(self, catalog: KnowledgeCatalog) -> None:
        """AC-MT3: id desconocido devuelve None."""
        assert catalog.temporal_record("paper:no-existe") is None

    def test_update_supercede_aristas_de_conceptos(
        self, catalog: KnowledgeCatalog
    ) -> None:
        """AC-MT6: actualizar contenido invalida aristas previas y activa nuevas."""
        catalog.index([_entry(tags=("viejo",), concepts=("concepto-viejo",))])
        catalog.index(
            [_entry(summary="nuevo", tags=("nuevo",), concepts=("concepto-nuevo",))]
        )
        activos = catalog.graph.query("catalog:paper:arxiv-2404.16130")
        destinos = {n["node"] for n in activos}
        assert "concept:concepto-nuevo" in destinos
        assert "concept:concepto-viejo" not in destinos
        hist = catalog.graph._graph["catalog:paper:arxiv-2404.16130"]
        old_edge = next(iter(hist["concept:concepto-viejo"].values()))
        assert old_edge["valid_until"]

    def test_indice_legacy_carga_y_actualiza(self, tmp_path: Path) -> None:
        """AC-MT3: indice previo sin campos temporales carga y versiona."""
        idx = tmp_path / "cat.index.json"
        cid = "paper:arxiv-2404.16130"
        idx.write_text(json.dumps(_legacy_payload(cid)), encoding="utf-8")
        cat = KnowledgeCatalog(
            store=FakeStore(), graph=KnowledgeGraph(), index_path=idx
        )

        rec = cat.temporal_record(cid)
        assert rec is not None
        assert rec["version"] == 1
        assert rec["revisions"] == []
        cat.index([_entry(summary="nueva")])
        rec2 = cat.temporal_record(cid)
        assert rec2 is not None
        assert rec2["version"] == 2
        assert rec2["revisions"][0]["title"] == "Vieja"

    @settings(max_examples=15, deadline=None, database=None)
    @given(st.lists(st.text(min_size=1, max_size=25), min_size=1, max_size=5))
    def test_pbt_version_es_historial_mas_uno(self, summaries: list[str]) -> None:
        """PBT: tras cualquier secuencia, version == len(revisions) + 1."""
        cat = KnowledgeCatalog(store=FakeStore(), graph=KnowledgeGraph())
        cid = _entry().catalog_id
        for summary in summaries:
            cat.index([_entry(summary=summary)])
        rec = cat.temporal_record(cid)
        assert rec is not None
        assert rec["version"] == len(rec["revisions"]) + 1
