"""Tests de refs locales del catalogo (AC-MC2)."""

from __future__ import annotations

import json
from pathlib import Path

from harness.memory_rag.knowledge_catalog_refs import missing_local_refs

_PREFIX = "local://DEV-SPACE/"


def test_ref_existente_no_es_faltante(tmp_path: Path) -> None:
    """Una ref local://DEV-SPACE que existe no se reporta."""
    doc = tmp_path / "proj" / "doc.md"
    doc.parent.mkdir(parents=True)
    doc.write_text("# doc", encoding="utf-8")

    assert missing_local_refs([_PREFIX + "proj/doc.md"], tmp_path) == []


def test_ref_ausente_se_reporta(tmp_path: Path) -> None:
    """Una ref local://DEV-SPACE inexistente se reporta."""
    url = _PREFIX + "proj/no-existe.md"

    assert missing_local_refs([url], tmp_path) == [url]


def test_ref_con_ancla_se_verifica_sin_ancla(tmp_path: Path) -> None:
    """El fragmento #seccion no impide verificar el archivo."""
    doc = tmp_path / "doc.md"
    doc.write_text("# doc", encoding="utf-8")

    assert missing_local_refs([_PREFIX + "doc.md#seccion"], tmp_path) == []


def test_ref_con_traversal_se_rechaza(tmp_path: Path) -> None:
    """Una ref que escapa del root DEV-SPACE se considera invalida."""
    outside = tmp_path.parent / "fuera.md"
    outside.write_text("fuera", encoding="utf-8")
    url = _PREFIX + "../fuera.md"

    assert missing_local_refs([url], tmp_path) == [url]


def test_otras_refs_local_se_ignoran(tmp_path: Path) -> None:
    """local://FRONTIER_RESEARCH no depende de DEV_SPACE_ROOT."""
    urls = ["local://FRONTIER_RESEARCH/x.md", "https://example.com/x"]

    assert missing_local_refs(urls, tmp_path) == []


def _write_seed(path: Path, url: str) -> None:
    """Escribe un seed minimo con una entrada."""
    entry = {
        "kind": "technique",
        "title": "Doc perdido",
        "url": url,
        "status": "evaluated",
    }
    path.write_text(json.dumps({"entries": [entry]}), encoding="utf-8")


def test_cli_verify_check_local_falla_con_hueco(
    tmp_path: Path, monkeypatch
) -> None:
    """verify --check-local devuelve 1 si falta una ref DEV-SPACE."""
    import sys

    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "scripts"))
    import knowledge_catalog as cli

    monkeypatch.setenv("DEV_SPACE_ROOT", str(tmp_path))
    seed = tmp_path / "seed.json"
    _write_seed(seed, _PREFIX + "no/existe.md")

    assert cli.main(["verify", str(seed), "--check-local"]) == 1

    real = tmp_path / "no" / "existe.md"
    real.parent.mkdir(parents=True)
    real.write_text("ok", encoding="utf-8")
    assert cli.main(["verify", str(seed), "--check-local"]) == 0
