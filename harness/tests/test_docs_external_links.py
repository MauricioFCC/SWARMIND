"""Tests del chequeo de enlaces externos de documentacion (sin red real)."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts import check_docs_links as links


def _doc(tmp_path: Path) -> Path:
    """Crea un Markdown con URLs repetidas y un enlace interno valido."""
    (tmp_path / "ok.md").write_text("# ok\n", encoding="utf-8")
    path = tmp_path / "doc.md"
    path.write_text(
        "[a](https://example.test/ok) [b](https://example.test/ok#x)\n"
        "[c](https://example.test/bad) [d](ok.md)\n"
        "[e](mailto:a@b.c) [f](https://example.test/boom)\n",
        encoding="utf-8",
    )
    return path


def test_extrae_urls_externas_deduplicadas(tmp_path: Path) -> None:
    """Extrae solo http(s), sin fragmento y deduplicadas."""
    path = _doc(tmp_path)
    urls = links.extract_external_urls([path])
    assert sorted(urls) == [
        "https://example.test/bad",
        "https://example.test/boom",
        "https://example.test/ok",
    ]
    assert urls["https://example.test/ok"] == path


def test_check_external_ok_y_fallos(tmp_path: Path) -> None:
    """2xx/3xx pasan; 404 y excepcion de red se reportan como fallos."""
    path = _doc(tmp_path)
    codes = {
        "https://example.test/ok": 301,
        "https://example.test/bad": 404,
    }

    def fetcher(url: str, timeout: float) -> int:
        if url.endswith("boom"):
            raise OSError("timeout simulado")
        return codes[url]

    checked, issues = links.check_external_links([path], fetcher=fetcher)
    assert checked == 3
    by_url = {issue.url: issue for issue in issues}
    assert by_url["https://example.test/bad"].reason == "HTTP 404"
    assert by_url["https://example.test/bad"].blocking is True
    assert "timeout simulado" in by_url["https://example.test/boom"].reason
    assert by_url["https://example.test/boom"].blocking is False
    assert "https://example.test/ok" not in by_url


def test_workflow_externo_semanal() -> None:
    """El workflow de enlaces externos es semanal y usa el checker --external."""
    root = Path(__file__).resolve().parents[2]
    workflow = (root / ".github" / "workflows" / "docs-external-links.yml").read_text(
        encoding="utf-8"
    )
    assert "schedule:" in workflow
    assert "--external" in workflow
    assert "check_docs_links.py" in workflow


def test_main_external_cli(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """--external usa el fetcher inyectado y combina exit code con enlaces."""
    path = _doc(tmp_path)
    assert links.main([str(path), "--external"], fetcher=lambda u, _t: 200) == 0
    out = capsys.readouterr().out
    assert "externos: 3 revisados, 0 fallidos" in out
    assert links.main(
        [str(path), "--external"], fetcher=lambda u, _t: 404 if "bad" in u else 200
    ) == 1
    out = capsys.readouterr().out
    assert "externos: 3 revisados, 1 fallidos" in out
    assert links.main([str(path)]) == 0
