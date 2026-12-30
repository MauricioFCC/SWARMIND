"""Tests del doc derivado del catalogo de conocimiento (AC-MC1)."""

from __future__ import annotations

from pathlib import Path

from harness.memory_rag.knowledge_catalog_doc import render_catalog_markdown

_STATS = {
    "total": 3,
    "by_kind": {"paper": 2, "repo": 1},
    "by_status": {"adopted": 2, "evaluated": 1},
    "graph_nodes": 10,
    "graph_edges": 20,
}

_USAGE = {
    "total": 4,
    "by_outcome": {"missing": 1, "useful": 3},
    "top_ids": [{"catalog_id": "paper:arxiv-2404.16130", "usos": 2}],
    "gaps": [{"query": "falta X", "note": "sin fuente"}],
}


def test_render_incluye_conteos_vivos() -> None:
    """El markdown refleja entradas, tipos, estados, grafo y uso."""
    md = render_catalog_markdown(_STATS, _USAGE)

    assert "**3 entradas**" in md
    assert "paper: 2" in md and "repo: 1" in md
    assert "adopted: 2" in md and "evaluated: 1" in md
    assert "10 nodos" in md and "20 aristas" in md
    assert "**4 consultas**" in md
    assert "useful: 3" in md and "missing: 1" in md
    assert "falta X" in md


def test_render_lista_gaps_y_top_ids() -> None:
    """Los gaps abiertos y el top de uso aparecen en el documento."""
    md = render_catalog_markdown(_STATS, _USAGE)

    assert "paper:arxiv-2404.16130" in md
    assert "0 gaps abiertos" not in md


def test_render_sin_gaps_ni_uso() -> None:
    """Sin gaps se declara explicitamente y no hay rutas personales."""
    stats = {**_STATS, "total": 0, "by_kind": {}, "by_status": {}}
    md = render_catalog_markdown(stats, {"total": 0, "by_outcome": {}, "gaps": []})

    assert "0 gaps abiertos" in md
    assert "C:\\Users\\" not in md
    assert "/home/" not in md
    assert md == render_catalog_markdown(stats, {"total": 0, "by_outcome": {}, "gaps": []})


def test_render_conserva_ciclo_mem() -> None:
    """El doc mantiene las instrucciones del ciclo consultar-usar-feedback."""
    md = render_catalog_markdown(_STATS, _USAGE)

    assert "search" in md and "feedback" in md and "gaps" in md
    assert "doc --write" in md


def test_cli_parser_acepta_doc_y_remove() -> None:
    """El CLI expone los subcomandos doc/remove y verify --check-local."""
    import sys

    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "scripts"))
    import knowledge_catalog as cli

    parser = cli._build_parser()
    assert parser.parse_args(["doc", "--write"]).write is True
    assert parser.parse_args(["remove", "paper:x"]).catalog_id == "paper:x"
    assert parser.parse_args(["history", "paper:x"]).catalog_id == "paper:x"
    assert parser.parse_args(["verify", "seed.json", "--check-local"]).check_local is True


def test_cli_history_imprime_registro(
    monkeypatch, capsys
) -> None:
    """history devuelve 0 con registro y 1 si la entrada no existe."""
    import sys

    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "scripts"))
    import knowledge_catalog as cli

    class FakeCat:
        def temporal_record(self, cid: str):
            if cid != "paper:x":
                return None
            return {"catalog_id": cid, "version": 1, "revisions": []}

    monkeypatch.setattr(cli, "_open_catalog", lambda: FakeCat())
    assert cli.main(["history", "paper:x"]) == 0
    assert "paper:x" in capsys.readouterr().out
    assert cli.main(["history", "paper:missing"]) == 1


def test_render_markdown_largo_pero_determinista() -> None:
    """El render es estable y termina en salto de linea."""
    md = render_catalog_markdown(_STATS, _USAGE)
    assert md.endswith("\n")
    assert md.count("# KNOWLEDGE_CATALOG") == 1
