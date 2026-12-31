"""Tests de generacion recursiva de la documentacion API (Griffe).

Verifican que `scripts/gen_docs_api.py` recorra submodulos anidados, omita
modulos privados/tests, limpie docs generados obsoletos y no deje enlaces
internos rotos.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from scripts import check_docs_links as links
from scripts import gen_docs_api as docs_api


def _fake_harness(root: Path) -> None:
    """Crea un harness ficticio con paquete anidado, privado y tests."""
    (root / "pkg" / "sub").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "__init__.py").write_text('"""Raiz."""\n', encoding="utf-8")
    (root / "tests" / "__init__.py").write_text('"""Tests."""\n', encoding="utf-8")
    (root / "pkg" / "__init__.py").write_text('"""Paquete."""\n', encoding="utf-8")
    (root / "pkg" / "_private.py").write_text('"""Privado."""\n', encoding="utf-8")
    (root / "pkg" / "core.py").write_text(
        '"""Core."""\n\ndef f(x: int, y: str = "a") -> int:\n'
        '    """Suma dos valores.\n\n'
        '    Args:\n        x: Primer valor.\n        y: Segundo valor.\n\n'
        '    Returns:\n        Resultado de la suma.\n\n'
        '    Raises:\n        ValueError: Si x es negativo.\n    """\n    return x + len(y)\n',
        encoding="utf-8",
    )
    (root / "pkg" / "sub" / "__init__.py").write_text(
        '"""Sub."""\n', encoding="utf-8"
    )
    (root / "pkg" / "sub" / "leaf.py").write_text(
        '"""Leaf."""\n\nclass C:\n    """Clase."""\n\n'
        '    def m(self) -> int:\n        """Metodo."""\n        return 1\n',
        encoding="utf-8",
    )


def test_genera_submodulos_anidados(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Genera docs para submodulos anidados y omite privados/tests."""
    root = tmp_path / "harness"
    _fake_harness(root)
    monkeypatch.setattr(docs_api, "_HARNESS_ROOT", root)
    out = tmp_path / "out"
    docs_api.generate("harness", out)
    names = {p.name for p in out.glob("*.md")}
    expected = {
        "README.md", "harness.pkg.md", "harness.pkg.core.md",
        "harness.pkg.sub.md", "harness.pkg.sub.leaf.md",
    }
    assert expected <= names
    assert "harness.pkg._private.md" not in names
    assert "harness.tests.md" not in names
    sub = (out / "harness.pkg.sub.md").read_text(encoding="utf-8")
    assert "harness.pkg.sub.leaf.md" in sub


def test_enlaces_generados_resuelven(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Todos los enlaces internos de los docs generados resuelven."""
    root = tmp_path / "harness"
    _fake_harness(root)
    monkeypatch.setattr(docs_api, "_HARNESS_ROOT", root)
    out = tmp_path / "out"
    docs_api.generate("harness", out)
    assert links.check_files(sorted(out.glob("*.md"))) == []


def test_limpia_documentos_generados_obsoletos(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Borra .md generados por Griffe que ya no corresponden al codigo."""
    root = tmp_path / "harness"
    _fake_harness(root)
    monkeypatch.setattr(docs_api, "_HARNESS_ROOT", root)
    out = tmp_path / "out"
    out.mkdir()
    stale = out / "harness.viejo.md"
    stale.write_text(f"{docs_api._HEADER}\n# viejo\n", encoding="utf-8")
    manual = out / "nota.md"
    manual.write_text("# nota manual\n", encoding="utf-8")
    docs_api.generate("harness", out)
    assert not stale.exists()
    assert manual.exists()


def test_render_documenta_params_returns_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Renderiza Args/Returns/Raises y metodos de clase publicos."""
    root = tmp_path / "harness"
    _fake_harness(root)
    monkeypatch.setattr(docs_api, "_HARNESS_ROOT", root)
    out = tmp_path / "out"
    docs_api.generate("harness", out)
    core = (out / "harness.pkg.core.md").read_text(encoding="utf-8")
    for token in ("**Parámetros:**", "**Retorna:**", "**Lanza:**", "`x`", "Suma"):
        assert token in core
    leaf = (out / "harness.pkg.sub.leaf.md").read_text(encoding="utf-8")
    assert "## `C`" in leaf and "### `m() -> int`" in leaf


def test_check_detecta_drift_y_obsoletos(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """--check no escribe y reporta desactualizados y obsoletos generados."""
    root = tmp_path / "harness"
    _fake_harness(root)
    monkeypatch.setattr(docs_api, "_HARNESS_ROOT", root)
    out = tmp_path / "out"
    docs_api.generate("harness", out)
    assert docs_api.check_docs("harness", out) == []
    core = out / "harness.pkg.core.md"
    core.write_text("viejo\n", encoding="utf-8")
    stale = out / "harness.viejo.md"
    stale.write_text(f"{docs_api._HEADER}\n# viejo\n", encoding="utf-8")
    issues = docs_api.check_docs("harness", out)
    assert any("desactualizado" in item and core.name in item for item in issues)
    assert any("obsoleto" in item and stale.name in item for item in issues)


def test_cli_check_dry_run_y_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """CLI soporta --check, --dry-run y error legible de paquete ausente."""
    root = tmp_path / "harness"
    _fake_harness(root)
    monkeypatch.setattr(docs_api, "_HARNESS_ROOT", root)
    out = tmp_path / "out"
    assert docs_api.main(["--dry-run", "--output", str(out)]) == 0
    assert not out.exists()
    assert docs_api.main(["--check", "--output", str(out)]) == 1
    assert docs_api.main(["--output", str(out)]) == 0
    assert docs_api.main(["--check", "--output", str(out)]) == 0
    assert docs_api.main(["--package", "no_existe", "--output", str(out)]) == 2
    captured = capsys.readouterr()
    assert "DRY-RUN" in captured.out and "sin drift" in captured.out
    assert "ERROR" in captured.err


def test_dry_run_no_escribe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """dry_run valida el paquete sin crear el directorio de salida."""
    root = tmp_path / "harness"
    _fake_harness(root)
    monkeypatch.setattr(docs_api, "_HARNESS_ROOT", root)
    out = tmp_path / "out"
    result = docs_api.generate("harness", out, dry_run=True)
    assert result == out / "README.md"
    assert not out.exists()


def _fake_flat(root: Path, names: list[str]) -> None:
    """Crea harness con modulos planos bajo pkg para el test PBT."""
    pkg = root / "pkg"
    pkg.mkdir(parents=True)
    (root / "__init__.py").write_text('"""Raiz."""\n', encoding="utf-8")
    (pkg / "__init__.py").write_text('"""Paquete."""\n', encoding="utf-8")
    for name in names:
        (pkg / f"{name}.py").write_text(f'"""Mod {name}."""\n', encoding="utf-8")


@settings(max_examples=3, deadline=None, database=None)
@given(st.lists(st.sampled_from(["core", "leaf", "utils", "extra"]), unique=True, min_size=1, max_size=3))
def test_pbt_cada_modulo_publico_tiene_md(names: list[str]) -> None:
    """Todo modulo publico generado tiene su .md y un README con enlaces."""
    with tempfile.TemporaryDirectory() as raw:
        base = Path(raw)
        root = base / "harness"
        _fake_flat(root, names)
        old = docs_api._HARNESS_ROOT
        docs_api._HARNESS_ROOT = root
        try:
            out = base / "out"
            docs_api.generate("harness", out)
            files = {p.name for p in out.glob("*.md")}
            assert {f"harness.pkg.{name}.md" for name in names} <= files
            assert links.check_files(sorted(out.glob("*.md"))) == []
        finally:
            docs_api._HARNESS_ROOT = old
