"""Tests del generador del sitio HTML/mdBook (sin mdbook real)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import build_docs_site as site


def _fake_repo(tmp_path: Path) -> Path:
    """Crea un repo minimo con book.toml y theme."""
    (tmp_path / "docs" / "theme").mkdir(parents=True)
    (tmp_path / "docs" / "theme" / "custom.css").write_text("", encoding="utf-8")
    (tmp_path / "docs" / "src" / "es").mkdir(parents=True)
    (tmp_path / "docs" / "src" / "en").mkdir(parents=True)
    (tmp_path / "book.toml").write_text(
        '[book]\ntitle = "T"\nlanguage = "en"\nsrc = "docs/src/en"\n'
        '[output.html]\ntheme = "docs/theme"\n'
        'additional-css = ["docs/theme/custom.css"]\n',
        encoding="utf-8",
    )
    return tmp_path


def test_render_config_es_y_en(tmp_path: Path) -> None:
    """Ajusta language, src y theme relativo al directorio temporal."""
    root = _fake_repo(tmp_path)
    base = (root / "book.toml").read_text(encoding="utf-8")
    es = site.render_book_toml(base, "es")
    en = site.render_book_toml(base, "en")
    assert 'language = "es"' in es and 'src = "../docs/src/es"' in es
    assert 'theme = "../docs/theme"' in es
    assert '"../docs/theme/custom.css"' in es
    assert 'language = "en"' in en and 'src = "../docs/src/en"' in en


def test_build_site_ejecuta_ambos_y_crea_landing(tmp_path: Path) -> None:
    """Construye ES/EN con runner inyectable y escribe index.html de entrada."""
    root = _fake_repo(tmp_path)
    dest = tmp_path / "docs" / "book"
    commands: list[list[str]] = []

    def runner(command: list[str], cwd: Path) -> int:
        commands.append(command)
        target = Path(command[command.index("--dest-dir") + 1])
        target.mkdir(parents=True, exist_ok=True)
        (target / "index.html").write_text("<html></html>", encoding="utf-8")
        return 0

    result = site.build_site(
        root, dest, languages=("es", "en"), mdbook_bin="mdbook", runner=runner
    )
    assert len(commands) == 2
    assert commands[0][0:2] == ["mdbook", "build"]
    assert result["languages"] == ["es", "en"]
    landing = (dest / "index.html").read_text(encoding="utf-8")
    assert "es/index.html" in landing and "en/index.html" in landing


def test_build_site_dry_run_no_escribe(tmp_path: Path) -> None:
    """--dry-run no crea dest ni ejecuta mdbook."""
    root = _fake_repo(tmp_path)
    dest = tmp_path / "docs" / "book"
    result = site.build_site(
        root, dest, languages=("es",), mdbook_bin="mdbook",
        runner=lambda _c, _w: 0, dry_run=True,
    )
    assert result["dry_run"] is True
    assert not dest.exists()


def test_build_site_falla_si_runner_falla(tmp_path: Path) -> None:
    """Un codigo de salida distinto de 0 lanza RuntimeError."""
    root = _fake_repo(tmp_path)
    try:
        site.build_site(
            root, tmp_path / "book", languages=("es",),
            mdbook_bin="mdbook", runner=lambda _c, _w: 1,
        )
    except RuntimeError as exc:
        assert "mdbook" in str(exc)
    else:
        raise AssertionError("debio lanzar RuntimeError")


def test_main_dry_run_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """main --dry-run --json no exige mdbook instalado y emite JSON."""
    root = _fake_repo(tmp_path)
    code = site.main([
        "--dry-run", "--json", "--lang", "es", "--root", str(root),
        "--dest", str(root / "docs" / "book"),
    ])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["dry_run"] is True and payload["languages"] == ["es"]
