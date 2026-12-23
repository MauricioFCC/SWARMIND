"""Tests de cobertura para scripts agent_notes, auto_compact y auto_fix_all.

Cubre harness/scripts/agent_notes.py, harness/scripts/auto_compact.py,
harness/scripts/auto_fix_all/__init__.py y __main__.py.
"""

from __future__ import annotations

import argparse
import json
import logging
import runpy
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

import harness.scripts.auto_fix_all.__main__ as auto_fix_main
from harness.scripts import agent_notes, auto_compact, auto_fix_all
from harness.scripts.auto_fix_all import runner as auto_fix_runner


def _args(**kwargs: Any) -> argparse.Namespace:
    """Crea un Namespace de argumentos con campos por defecto razonables."""
    defaults: dict[str, Any] = {
        "title": "Titulo",
        "content": "Contenido",
        "category": None,
        "tags": "",
        "source": None,
        "query": "transformers",
        "limit": 5,
        "remove": False,
    }
    defaults.update(kwargs)
    return argparse.Namespace(**defaults)


class _FakeVectorStore:
    """Doble en memoria de LanceVectorStore para tests sin disco."""

    def __init__(
        self,
        collections: list[str] | None = None,
        results: list[dict[str, Any]] | None = None,
        search_exc: Exception | None = None,
    ) -> None:
        """Inicializa el doble con colecciones y resultados configurables."""
        self.collections = list(collections or [])
        self.results = results or []
        self.search_exc = search_exc
        self.created: list[str] = []
        self.inserted: list[tuple[str, tuple[int, ...], list[dict[str, Any]]]] = []

    def list_collections(self) -> list[str]:
        """Devuelve las colecciones existentes."""
        return list(self.collections)

    def create_collection(self, name: str) -> None:
        """Registra la creacion de una coleccion."""
        self.collections.append(name)
        self.created.append(name)

    def search(self, collection: str, vec: Any, top_k: int = 5) -> list[dict[str, Any]]:
        """Devuelve resultados simulados o lanza el error configurado."""
        if self.search_exc is not None:
            raise self.search_exc
        return self.results

    def insert(
        self, collection: str, vectors: Any, metadatas: list[dict[str, Any]]
    ) -> None:
        """Registra una insercion con forma de vectores."""
        self.inserted.append((collection, tuple(vectors.shape), metadatas))


class _FakeCognition:
    """Doble de CognitionSync que acumula lecciones en memoria."""

    def __init__(self) -> None:
        """Inicializa la lista de lecciones."""
        self.lessons: list[dict[str, Any]] = []

    def add_lesson(self, **kwargs: Any) -> None:
        """Registra los argumentos de la leccion creada."""
        self.lessons.append(kwargs)


class TestAgentNotes:
    """Cobertura de harness/scripts/agent_notes.py."""

    def test_parse_meta_and_group_notes(self) -> None:
        """_parse_meta decodifica JSON y _group_notes agrupa por categoria."""
        assert agent_notes._parse_meta({"metadata": {"category": "a"}}) == {"category": "a"}
        assert agent_notes._parse_meta({"metadata": json.dumps({"category": "b"})}) == {
            "category": "b"
        }
        assert agent_notes._parse_meta({"metadata": "{invalido"}) == {}
        assert agent_notes._parse_meta({}) == {}
        results = [
            {"metadata": {"category": "cat", "title": "t1"}},
            {"metadata": json.dumps({"title": "t2"})},
        ]
        groups = agent_notes._group_notes(results)
        assert len(groups["cat"]) == 1
        assert len(groups["general"]) == 1

    def test_cmd_write_inserts_note(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """cmd_write asegura coleccion e inserta metadata con tags."""
        store = _FakeVectorStore()
        monkeypatch.setattr(agent_notes, "LanceVectorStore", lambda: store)
        monkeypatch.setattr(
            agent_notes,
            "fallback_embedding",
            lambda text: np.ones(agent_notes.EMBEDDING_DIM, dtype=np.float32),
        )
        agent_notes.cmd_write(_args(tags="uno,dos"))
        assert store.created == [agent_notes.NOTES_COLLECTION]
        collection, shape, metas = store.inserted[0]
        assert collection == agent_notes.NOTES_COLLECTION
        assert shape == (1, agent_notes.EMBEDDING_DIM)
        assert metas[0]["tags"] == ["uno", "dos"]
        assert metas[0]["category"] == "general"

    def test_cmd_list_and_empty_paths(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """cmd_list imprime notas agrupadas y tolera errores de busqueda."""
        results = [
            {"metadata": {"category": "cat", "title": "Nota1", "created_at": "2026-01-02"}}
        ]
        store = _FakeVectorStore(results=results)
        monkeypatch.setattr(agent_notes, "LanceVectorStore", lambda: store)
        agent_notes.cmd_list(_args())
        out = capsys.readouterr().out
        assert "[cat]" in out
        assert "Nota1 (2026-01-02)" in out
        failing = _FakeVectorStore(search_exc=RuntimeError("db caida"))
        monkeypatch.setattr(agent_notes, "LanceVectorStore", lambda: failing)
        caplog.set_level(logging.INFO, logger=agent_notes.logger.name)
        agent_notes.cmd_list(_args())
        assert "No notes found." in caplog.text

    def test_cmd_search_and_recent(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """cmd_search muestra resultados y cmd_recent lista notas."""
        results = [
            {
                "metadata": json.dumps(
                    {"title": "T1", "content": "texto", "category": "c", "created_at": "2026-01-02T10:00"}
                ),
                "score": 0.91,
            },
            {"metadata": {"title": "T2", "content": "x", "created_at": "2026-02-03T11:22"}},
        ]
        store = _FakeVectorStore(results=results)
        monkeypatch.setattr(agent_notes, "LanceVectorStore", lambda: store)
        monkeypatch.setattr(
            agent_notes,
            "fallback_embedding",
            lambda text: np.ones(agent_notes.EMBEDDING_DIM, dtype=np.float32),
        )
        agent_notes.cmd_search(_args(query="hola"))
        out = capsys.readouterr().out
        assert "Results for 'hola':" in out
        assert "T1" in out
        agent_notes.cmd_recent(_args(limit=2))
        recent = capsys.readouterr().out
        assert "c - T1" in recent
        assert "T2" in recent

    def test_cmd_export_markdown_and_error(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """cmd_export imprime markdown y maneja errores de store."""
        results = [
            {
                "metadata": {
                    "category": "cat",
                    "title": "Nota",
                    "content": "cuerpo",
                    "tags": ["a", "b"],
                    "created_at": "2026-03-04",
                }
            }
        ]
        store = _FakeVectorStore(results=results)
        monkeypatch.setattr(agent_notes, "LanceVectorStore", lambda: store)
        agent_notes.cmd_export(_args())
        out = capsys.readouterr().out
        assert "# Agent Notes" in out
        assert "### Nota" in out
        assert "*Tags: a, b*" in out
        failing = _FakeVectorStore(search_exc=RuntimeError("x"))
        monkeypatch.setattr(agent_notes, "LanceVectorStore", lambda: failing)
        agent_notes.cmd_export(_args())
        assert "No notes found." in capsys.readouterr().out

    def test_parser_and_main_dispatch(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """El parser construye subcomandos y main despacha o muestra ayuda."""
        parser = agent_notes._build_parser()
        parsed = parser.parse_args(["search", "q", "--limit", "3"])
        assert parsed.command == "search"
        assert parsed.limit == 3
        called: list[str] = []
        monkeypatch.setattr(agent_notes, "cmd_list", lambda args: called.append("list"))
        monkeypatch.setattr("sys.argv", ["agent_notes.py", "list"])
        agent_notes.main()
        assert called == ["list"]
        monkeypatch.setattr("sys.argv", ["agent_notes.py"])
        agent_notes.main()
        assert "usage:" in capsys.readouterr().out


class TestAutoCompact:
    """Cobertura de harness/scripts/auto_compact.py."""

    def test_parse_and_group_entries(self) -> None:
        """Parsea metadata JSON y agrupa entries por dominio."""
        results = [
            {"metadata": {"domain": "d1", "content": "a"}},
            {"metadata": json.dumps({"domain": "d2", "content": "b"})},
            {"metadata": "{roto"},
        ]
        entries = auto_compact._parse_cognition_entries(results)
        assert entries[0]["domain"] == "d1"
        assert entries[1]["domain"] == "d2"
        assert entries[2] == {}
        groups = auto_compact._group_entries_by_domain(entries)
        assert len(groups["d1"]) == 1
        assert len(groups["general"]) == 1

    def test_collect_and_summary(self) -> None:
        """Recolecta tags, scores y snippets y arma resumen."""
        compress = [
            {
                "domain": "ml",
                "content": "contenido uno",
                "tags": ["b", "a", 3],
                "metrics": {"overall_score": 0.8},
            },
            {
                "domain": "ml",
                "content": "contenido dos",
                "tags": ["a"],
                "metrics": {"overall_score": 0.4},
            },
        ]
        tags, scores, snippets = auto_compact._collect_compaction_data(compress)
        assert tags == {"a", "b"}
        assert scores == [0.8, 0.4]
        assert len(snippets) == 2
        summary, avg = auto_compact._build_compaction_summary(
            "ml", compress, tags, scores, snippets
        )
        assert avg == pytest.approx(0.6)
        assert "[COMPACTED] 2 entries from 'ml'" in summary
        assert summary.endswith("contenido dos")

    def test_process_domain_group_skips_and_dry_run(self) -> None:
        """Grupos pequenos o nudge.auto se omiten; dry_run no escribe."""
        cognition = _FakeCognition()
        stats = {"groups_found": 0, "entries_compressed": 0}
        small = [{"domain": "d"} for _ in range(2)]
        auto_compact._process_domain_group("d", small, cognition, stats, False)
        many = [{"domain": "nudge.auto"} for _ in range(40)]
        auto_compact._process_domain_group("nudge.auto", many, cognition, stats, False)
        assert stats == {"groups_found": 0, "entries_compressed": 0}
        group = [
            {"domain": "d", "created_at": f"2026-01-{i:02d}", "content": "x"}
            for i in range(1, 34)
        ]
        auto_compact._process_domain_group("d", group, cognition, stats, dry_run=True)
        assert stats["groups_found"] == 1
        assert stats["entries_compressed"] == 0
        assert cognition.lessons == []

    def test_process_domain_group_writes_lesson(self) -> None:
        """Grupo grande crea leccion compactada y suma estadisticas."""
        cognition = _FakeCognition()
        stats = {"groups_found": 0, "entries_compressed": 0}
        group = [
            {
                "domain": "d",
                "created_at": f"2026-01-{i:02d}",
                "content": f"c{i}",
                "tags": ["t"],
                "metrics": {"overall_score": 0.5},
            }
            for i in range(1, 36)
        ]
        auto_compact._process_domain_group("d", group, cognition, stats, dry_run=False)
        assert stats == {"groups_found": 1, "entries_compressed": 25}
        assert len(cognition.lessons) == 1
        lesson = cognition.lessons[0]
        assert lesson["title"].startswith("[COMPACTED] d: 25 entries")
        assert lesson["metrics"]["kept_count"] == 10
        assert lesson["metrics"]["original_count"] == 35

    def test_compact_store_empty_and_error(self) -> None:
        """compact_cognition_store tolera error y store vacio."""
        cognition = _FakeCognition()
        failing = _FakeVectorStore(search_exc=RuntimeError("sin db"))
        stats = auto_compact.compact_cognition_store(failing, cognition)
        assert stats == {"groups_found": 0, "entries_compressed": 0}
        empty = _FakeVectorStore(results=[])
        stats = auto_compact.compact_cognition_store(empty, cognition)
        assert stats == {"groups_found": 0, "entries_compressed": 0}

    def test_compact_store_compacts_large_domain(self) -> None:
        """compact_cognition_store compacta dominios sobre el umbral."""
        results = [
            {
                "metadata": {
                    "domain": "d",
                    "created_at": f"2026-01-{i:02d}",
                    "content": f"c{i}",
                    "tags": ["x"],
                    "metrics": {"overall_score": 0.7},
                }
            }
            for i in range(1, 36)
        ]
        store = _FakeVectorStore(results=results)
        cognition = _FakeCognition()
        stats = auto_compact.compact_cognition_store(store, cognition, dry_run=False)
        assert stats["groups_found"] == 1
        assert stats["entries_compressed"] == 25
        assert len(cognition.lessons) == 1

    def test_main_dry_run(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """main ejecuta compactacion y reporta dry-run."""
        store = _FakeVectorStore(results=[])
        monkeypatch.setattr(auto_compact, "LanceVectorStore", lambda: store)
        monkeypatch.setattr(
            auto_compact, "CognitionSync", lambda vector_store=None: _FakeCognition()
        )
        monkeypatch.setattr("sys.argv", ["auto_compact.py", "--dry-run"])
        auto_compact.main()
        stats = auto_compact.compact_cognition_store(store, _FakeCognition())
        assert stats["groups_found"] == 0


class TestAutoFixAll:
    """Cobertura de harness/scripts/auto_fix_all/__init__.py y __main__.py."""

    def test_package_exports_and_missing_file(self, tmp_path: Path) -> None:
        """El paquete re-exporta API y fix_file tolera archivo inexistente."""
        for name in ("PROJECT_ROOT", "SCOPES", "SKIP_FILES", "fix_file", "main"):
            assert name in auto_fix_all.__all__
        stats = auto_fix_all.fix_file(tmp_path / "no_existe.py")
        assert stats == {
            "prints_to_logging": 0,
            "type_hints": 0,
            "docstrings": 0,
            "todos": 0,
        }

    def test_fix_file_dry_run_and_apply(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """fix_file detecta print y solo escribe si no es dry_run."""
        monkeypatch.setattr(auto_fix_runner, "PROJECT_ROOT", tmp_path)
        filepath = tmp_path / "sample.py"
        original = 'def f():\n    print("hola")\n'
        filepath.write_text(original, encoding="utf-8")
        stats = auto_fix_all.fix_file(filepath, dry_run=True)
        assert stats["prints_to_logging"] == 1
        assert filepath.read_text(encoding="utf-8") == original
        stats = auto_fix_all.fix_file(filepath, dry_run=False)
        updated = filepath.read_text(encoding="utf-8")
        assert stats["prints_to_logging"] == 1
        assert "logger.info" in updated

    def test_main_iterates_files(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """main recolecta archivos, agrega stats y soporta --dry-run."""
        target = tmp_path / "a.py"
        target.write_text("x = 1\n", encoding="utf-8")
        monkeypatch.setattr(auto_fix_runner, "PROJECT_ROOT", tmp_path)
        monkeypatch.setattr(auto_fix_runner, "_collect_py_files", lambda: [target])
        calls: list[tuple[Path, bool]] = []

        def _fake_fix(filepath: Path, dry_run: bool = False) -> dict[str, int]:
            """Registra la llamada y devuelve estadisticas simuladas."""
            calls.append((filepath, dry_run))
            return {
                "prints_to_logging": 1,
                "type_hints": 0,
                "docstrings": 0,
                "todos": 0,
            }

        monkeypatch.setattr(auto_fix_runner, "fix_file", _fake_fix)
        monkeypatch.setattr("sys.argv", ["auto_fix_all", "--dry-run"])
        auto_fix_runner.main()
        assert calls == [(target, True)]

    def test_dunder_main(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """__main__ invoca main del paquete al ejecutarse como script."""
        assert auto_fix_main.main is auto_fix_all.main
        calls: list[bool] = []
        monkeypatch.setattr(auto_fix_all, "main", lambda: calls.append(True))
        sys.modules.pop("harness.scripts.auto_fix_all.__main__", None)
        runpy.run_module("harness.scripts.auto_fix_all", run_name="__main__")
        assert calls == [True]
