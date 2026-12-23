"""Tests CLI de `swarmind run` y `swarmind map` (specs 11.125)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import swarmind as cli


def _runner(output: str, code: int = 0, ms: int = 7):
    """Crea un runner inyectable que registra llamadas."""
    calls: list[tuple[tuple[str, ...], str]] = []

    def run(command, cwd=None):
        calls.append((tuple(command), str(cwd)))
        return code, output, ms

    return run, calls


def test_cli_run_json_propaga_exit_y_stats(capsys: pytest.CaptureFixture[str]) -> None:
    """run --json devuelve stats comprimidas y propaga el exit code."""
    raw = "same\nsame\n\x1b[31merror\x1b[0m\n" * 30
    runner, calls = _runner(raw, code=3, ms=42)
    code = cli.main(["run", "--json", "--", "tool", "--flag"], runner=runner)
    payload = json.loads(capsys.readouterr().out)
    assert code == 3
    assert payload["exit"] == 3
    assert payload["stats"]["raw_chars"] == len(raw)
    assert payload["stats"]["out_chars"] == len(payload["output"])
    assert payload["stats"]["out_chars"] < payload["stats"]["raw_chars"]
    assert calls and calls[0][0] == ("tool", "--flag")


def test_cli_run_humano_stdout_y_resumen_stderr(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """run sin --json imprime salida comprimida y resumen en stderr."""
    raw = "linea\nlinea\nlinea\n"
    runner, _ = _runner(raw, code=0, ms=5)
    assert cli.main(["run", "echo", "hola"], runner=runner) == 0
    captured = capsys.readouterr()
    assert captured.out.strip() == "linea"
    assert "[run]" in captured.err
    assert "saved=" in captured.err


def test_cli_run_sin_comando_exit_2(capsys: pytest.CaptureFixture[str]) -> None:
    """run sin comando devuelve 2 con error accionable."""
    assert cli.main(["run"]) == 2
    assert "comando" in capsys.readouterr().err.lower()


def test_cli_run_respeta_presupuesto(capsys: pytest.CaptureFixture[str]) -> None:
    """--max-lines se pasa a la compresion."""
    raw = "\n".join(f"row {i}" for i in range(80))
    runner, _ = _runner(raw)
    assert cli.main(["run", "--max-lines", "10", "--json", "cmd"], runner=runner) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["stats"]["truncated"] is True
    assert len(payload["output"].splitlines()) <= 11


def _write_repo(tmp_path: Path, include_tests: bool = False) -> None:
    """Crea repo fixture con un modulo y un test."""
    (tmp_path / "mod.py").write_text(
        "def alpha(x: int) -> int:\n    return x + 1\n\n"
        "class Beta:\n    def run(self) -> None:\n        pass\n",
        encoding="utf-8",
    )
    if include_tests:
        tests = tmp_path / "tests"
        tests.mkdir()
        (tests / "test_mod.py").write_text(
            "def test_alpha() -> None:\n    assert True\n", encoding="utf-8"
        )


def test_cli_map_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """map --json expone text y stats con 4 claves."""
    _write_repo(tmp_path)
    code = cli.main(["map", "--root", str(tmp_path), "--budget", "500", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 0
    assert "alpha" in payload["text"]
    assert set(payload["stats"]) == {"files", "symbols", "kept", "tokens"}
    assert payload["stats"]["files"] == 1
    assert payload["stats"]["tokens"] <= 500


def test_cli_map_humano_y_tests_excluidos(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """map humano muestra resumen y excluye tests por defecto."""
    _write_repo(tmp_path, include_tests=True)
    assert cli.main(["map", "--root", str(tmp_path), "--budget", "500"]) == 0
    out = capsys.readouterr().out
    assert "# repomap files=" in out
    assert "test_alpha" not in out
    assert cli.main(
        ["map", "--root", str(tmp_path), "--budget", "500", "--include-tests"]
    ) == 0
    assert "test_alpha" in capsys.readouterr().out


def test_map_incluye_archivo_con_bom(tmp_path: Path) -> None:
    """Un modulo con BOM UTF-8 no se omite en el RepoMap."""
    _write_repo(tmp_path)
    (tmp_path / "bom.py").write_text(
        "\ufeffdef gamma() -> int:\n    return 7\n", encoding="utf-8"
    )
    from harness.context.repomap import build_repomap

    repomap = build_repomap(tmp_path, budget_tokens=500)
    assert "gamma" in repomap.text


def test_cli_map_root_invalido_exit_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Root inexistente devuelve exit 2 con error."""
    missing = tmp_path / "no-existe"
    assert cli.main(["map", "--root", str(missing)]) == 2
    assert "root" in capsys.readouterr().err.lower()
