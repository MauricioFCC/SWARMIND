"""Tests de seleccion incremental de tests (swarmind test --changed)."""

from __future__ import annotations

from pathlib import Path

import pytest

from harness.quality.test_selector import parse_porcelain, select_tests
from scripts import swarmind as cli


def _repo(tmp_path: Path) -> None:
    """Crea repo fixture harness/pkg/a.py + b.py y test de a."""
    pkg = tmp_path / "harness" / "pkg"
    tests = tmp_path / "harness" / "tests"
    pkg.mkdir(parents=True)
    tests.mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "a.py").write_text("def alpha() -> int:\n    return 1\n", encoding="utf-8")
    (pkg / "b.py").write_text(
        "from harness.pkg.a import alpha\n\ndef beta() -> int:\n    return alpha()\n",
        encoding="utf-8",
    )
    (tests / "test_a.py").write_text(
        "from harness.pkg.a import alpha\n\ndef test_alpha() -> None:\n    assert alpha() == 1\n",
        encoding="utf-8",
    )
    (tests / "test_b.py").write_text(
        "from harness.pkg.b import beta\n\ndef test_beta() -> None:\n    assert beta() == 1\n",
        encoding="utf-8",
    )


def test_select_tests_directo_e_indirecto(tmp_path: Path) -> None:
    """Cambiar a.py selecciona test_a (directo) y test_b (import transitivo)."""
    _repo(tmp_path)
    selected = select_tests(tmp_path, ["harness/pkg/a.py"])
    assert selected == ["harness/tests/test_a.py", "harness/tests/test_b.py"]


def test_select_tests_de_un_test_es_si_mismo(tmp_path: Path) -> None:
    """Cambiar un test existente lo selecciona a el mismo."""
    _repo(tmp_path)
    assert select_tests(tmp_path, ["harness/tests/test_a.py"]) == [
        "harness/tests/test_a.py"
    ]
    assert select_tests(tmp_path, []) == []


def test_select_tests_sin_mapeo_devuelve_vacio(tmp_path: Path) -> None:
    """Archivo desconocido o no-test sin imports no selecciona nada."""
    _repo(tmp_path)
    assert select_tests(tmp_path, ["docs/README.md"]) == []
    assert select_tests(tmp_path, ["harness\\pkg\\a.py"]) == [
        "harness/tests/test_a.py",
        "harness/tests/test_b.py",
    ]


def test_parse_porcelain_formatos() -> None:
    """Parsea modified, untracked, rename y comillas."""
    out = (
        ' M harness/pkg/a.py\n'
        '?? harness/pkg/new.py\n'
        'R  old.py -> harness/pkg/b.py\n'
        ' M "harness/pkg/c.py"\n'
    )
    assert parse_porcelain(out) == [
        "harness/pkg/a.py",
        "harness/pkg/b.py",
        "harness/pkg/c.py",
        "harness/pkg/new.py",
    ]
    assert parse_porcelain("") == []


def test_cli_test_changed_selecciona_tests(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """--changed consulta git status y ejecuta solo tests afectados."""
    calls: list[tuple[str, ...]] = []

    def runner(command, cwd=None):
        calls.append(tuple(command))
        if command[:2] == ["git", "status"]:
            return 0, " M harness/quality/shell_compress.py\n", 1
        return 0, "1 passed", 3

    assert cli.main(["test", "--changed"], runner=runner) == 0
    out = capsys.readouterr().out
    assert "tests afectados" in out
    assert calls[0][:2] == ("git", "status")
    assert "harness/tests/test_shell_compress.py" in calls[1]


def test_cli_test_changed_fallback_sin_mapeo(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Modulo harness sin tests mapeados hace fallback a targets."""
    calls: list[tuple[str, ...]] = []

    def runner(command, cwd=None):
        calls.append(tuple(command))
        if command[:2] == ["git", "status"]:
            return 0, " M harness/scripts/tools.py\n", 1
        return 0, "1 passed", 3

    assert cli.main(["test", "--changed"], runner=runner) == 0
    assert "fallback" in capsys.readouterr().err
    assert "harness/tests" in calls[1]


def test_cli_test_changed_sin_cambios_no_ejecuta_pytest(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Sin cambios no corre pytest y devuelve 0."""
    calls: list[tuple[str, ...]] = []

    def runner(command, cwd=None):
        calls.append(tuple(command))
        return 0, "", 1

    assert cli.main(["test", "--changed"], runner=runner) == 0
    assert len(calls) == 1
    assert "sin tests afectados" in capsys.readouterr().out
