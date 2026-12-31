"""Cobertura SP-21 grupo C parte 1: cli, config, display, reporting, tools y whitelist.

Ejercita caminos felices y de error de los modulos sin cobertura usando
``tmp_path``, ``monkeypatch``, ``capsys`` y mocks; no toca el repo real.
"""
from __future__ import annotations

import builtins
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from harness import vulture_whitelist
from harness.scripts import tools as tools_mod
from harness.scripts.end_of_iteration import cli, config, display, reporting


def _sample_report(**overrides: Any) -> dict[str, Any]:
    """Construye un reporte completo para probar display."""
    data: dict[str, Any] = {
        "timestamp": "2026-12-23T10:11:12.123456+00:00",
        "elapsed_seconds": 1.5,
        "bugs_found": 5, "bugs_critical": 2, "bugs_major": 1, "bugs_minor": 2,
        "bugs_fixed": 1, "bugs_needs_review": 4,
        "security_issues": 1, "secrets_found": 1,
        "docs_updated": 0, "docs_stale": 1,
        "token_report": {
            "tokens_input_total": 1200, "tokens_output_total": 300,
            "costo_estimado_usd": 0.12, "tokens_ahorrados_por_routing": 100,
            "tokens_ahorrados_por_skills": 50, "tokens_ahorrados_por_hitl": 10,
            "eficiencia": {"routing": "60% ahorro", "raro": "sin-porcentaje", "bad": "x% y"},
        },
        "commit_message_suggested": "feat: " + "a" * 220,
        "files_changed": [f"f{i}.py" for i in range(12)],
    }
    data.update(overrides)
    return data


def test_cli_parser_happy_y_error() -> None:
    """Construye el parser, parsea flags y rechaza opciones invalidas."""
    parser = cli.build_parser()
    assert "--quick" in parser.format_help()
    args = cli.parse_args(["--quick", "--skip-sec", "--pre-commit"])
    assert args.quick and args.skip_security and args.pre_commit
    defaults = cli.parse_args([])
    assert not defaults.watch and not defaults.auto
    with pytest.raises(SystemExit):
        cli.parse_args(["--desconocido"])


def test_config_colores_y_ascii_fallback() -> None:
    """Colorea mensajes y reemplaza caracteres no ASCII de forma segura."""
    assert config._ok("ok").startswith("\033[")
    assert config._warn("w") and config._err("e")
    assert config._bold("b") and config._cyan("c")
    texto = "a\u2014b\u2500c\u2019d\u26a1e\U0001f50d"
    safe = config._ascii_fallback(texto)
    assert "a--b-c'd" in safe and "!" in safe and "[SEARCH]" in safe


def test_config_unicode_detection(monkeypatch: pytest.MonkeyPatch) -> None:
    """Detecta soporte Unicode y ASCII segun la codificacion de stdout."""
    monkeypatch.setattr(config.sys, "stdout", SimpleNamespace(encoding="utf-8"))
    assert config._supports_unicode() is True
    monkeypatch.setattr(config.sys, "stdout", SimpleNamespace(encoding="ascii"))
    assert config._supports_unicode() is False


def test_config_safe_print_y_banner(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Imprime con fallback ASCII y muestra banners con o sin Unicode."""
    monkeypatch.setattr(config, "_supports_unicode", lambda: True)
    config._safe_print("hola")
    config._print_banner("Titulo", "*")
    assert "hola" in capsys.readouterr().out
    monkeypatch.setattr(config, "_supports_unicode", lambda: False)
    config._safe_print("x\u2500y")
    config._print_banner("Titulo", "*")
    out = capsys.readouterr().out
    assert "x-y" in out and "Titulo" in out and "-" * 60 in out


def test_config_load_y_defaults(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Carga YAML valido, cae a defaults con YAML invalido y expone defaults."""
    cfg_file = tmp_path / "iteration_config.yaml"
    cfg_file.write_text("pipeline:\n  phases:\n    bug_hunting: false\n", encoding="utf-8")
    monkeypatch.setattr(config, "CONFIG_PATH", cfg_file)
    loaded = config._load_config()
    assert loaded["pipeline"]["phases"]["bug_hunting"] is False
    cfg_file.write_text("[invalido", encoding="utf-8")
    fallback = config._load_config()
    assert fallback["bug_hunting"]["max_file_lines"] == 500
    assert "WARN" in capsys.readouterr().out
    assert config._default_config()["tokens"]["warn_threshold_input"] == 100000
    assert config._default_bug_hunting_config()["exclude_patterns"]
    assert config._default_security_config()["secret_patterns"]
    assert config._default_docs_config()["modules_to_docs_map"]


def test_config_rel_project_y_exclusion(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Calcula ruta relativa portable, fallback externo y patrones exclude."""
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)
    inside = tmp_path / "sub" / "mod.py"
    inside.parent.mkdir()
    inside.write_text("x = 1\n", encoding="utf-8")
    assert Path(config._rel_project(inside)) == Path("sub") / "mod.py"
    outside = tmp_path.parent / "fuera.py"
    assert Path(config._rel_project(outside)) == outside.resolve()
    assert config._should_exclude(str(inside), ["*/__pycache__/*"]) is False
    assert config._should_exclude("a/__pycache__/x.py", ["*/__pycache__/*"]) is True


def test_config_file_helpers(tmp_path: Path) -> None:
    """Filtra archivos Python, camina el arbol y lee lineas con fallback."""
    (tmp_path / "a.py").write_text("a = 1\nb = 2\n", encoding="utf-8")
    (tmp_path / "b.txt").write_text("texto", encoding="utf-8")
    cache = tmp_path / "__pycache__"
    cache.mkdir()
    (cache / "d.py").write_text("x = 1\n", encoding="utf-8")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "c.py").write_text("y = 2\n", encoding="utf-8")
    assert config._is_python_file("x.py") is True
    assert config._is_python_file("x.pyc") is False
    found = config._walk_py_files(str(tmp_path), ["__pycache__"])
    assert sorted(Path(p).name for p in found) == ["a.py", "c.py"]
    lines, total = config._read_file_lines(str(tmp_path / "a.py"))
    assert len(lines) == 2 and total == 2
    assert config._read_file_lines(str(tmp_path / "missing.py")) == ([], 0)


def test_config_has_changed_files_in_dir() -> None:
    """Detecta archivos bajo prefijo normalizando separadores."""
    good = str(Path("harness") / "memory_rag" / "a.py")
    bad = str(Path("harness") / "other" / "a.py")
    assert config._has_changed_files_in_dir(["harness/memory_rag/a.py"], "harness/memory_rag/")
    assert config._has_changed_files_in_dir([good], "harness/memory_rag/")
    assert not config._has_changed_files_in_dir([bad], "harness/memory_rag/")


def test_config_git_helpers_monkeypatch(monkeypatch: pytest.MonkeyPatch) -> None:
    """Extrae listas de archivos git con subprocess simulado."""
    def fake_run(cmd: list[str], **kwargs: Any) -> SimpleNamespace:
        if cmd[:2] == ["git", "rev-list"]:
            return SimpleNamespace(returncode=0, stdout="3\n", stderr="")
        if "HEAD~1..HEAD" in cmd:
            return SimpleNamespace(returncode=0, stdout="a.py\nb.py\n", stderr="")
        if "--cached" in cmd:
            return SimpleNamespace(returncode=0, stdout="b.py\n", stderr="")
        if "--name-only" in cmd:
            return SimpleNamespace(returncode=0, stdout="a.py\n", stderr="")
        return SimpleNamespace(returncode=1, stdout="", stderr="err")

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert config._get_git_changed_files() == ["a.py"]
    assert sorted(config._get_git_uncommitted()) == ["a.py", "b.py"]
    assert config._get_changed_files_since_last_commit() == ["a.py", "b.py"]


def test_config_git_helpers_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ante error de subprocess devuelve listas vacias sin propagar."""
    def boom(*args: Any, **kwargs: Any) -> Any:
        raise OSError("git no disponible")

    monkeypatch.setattr(subprocess, "run", boom)
    assert config._get_git_changed_files() == []
    assert config._get_git_uncommitted() == []
    assert config._get_changed_files_since_last_commit() == []


def test_display_list_y_get_last_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Lista reportes ordenados, omite JSON invalido y recupera el ultimo."""
    reports_dir = tmp_path / "db" / "iteration_reports"
    monkeypatch.setattr(display, "HARNESS_ROOT", tmp_path)
    assert display.list_iteration_reports() == []
    assert display.get_last_report() is None
    assert "WARN" in capsys.readouterr().out
    reports_dir.mkdir(parents=True)
    (reports_dir / "report_20260101_iter0001.json").write_text(
        json.dumps({"timestamp": "t1"}), encoding="utf-8"
    )
    (reports_dir / "report_20260102_iter0002.json").write_text("{roto", encoding="utf-8")
    (reports_dir / "report_20260103_iter0003.json").write_text(
        json.dumps({"timestamp": "t3"}), encoding="utf-8"
    )
    listed = display.list_iteration_reports(0)
    assert [r["timestamp"] for r in listed] == ["t3", "t1"]
    assert listed[0]["_file"] == "report_20260103_iter0003.json" and listed[0]["_path"]
    assert display.get_last_report() == {"timestamp": "t3"}


def test_display_print_last_report_y_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Imprime el ultimo reporte y reporta errores de lectura."""
    monkeypatch.setattr(display, "HARNESS_ROOT", tmp_path)
    display.print_last_report()
    assert "No hay reportes" in capsys.readouterr().out
    reports_dir = tmp_path / "db" / "iteration_reports"
    reports_dir.mkdir(parents=True)
    path = reports_dir / "report_20260101_iter0001.json"
    path.write_text(json.dumps(_sample_report()), encoding="utf-8")
    display.print_last_report()
    out = capsys.readouterr().out
    assert "2026-12-23T10:11:12" in out and "Costo:" in out
    assert "12 cambiados" in out
    path.write_text("{malo", encoding="utf-8")
    display.print_last_report()
    assert "No se pudo leer" in capsys.readouterr().out


def test_display_history_y_filas(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Muestra historial vacio y con paginacion usando filas formateadas."""
    monkeypatch.setattr(display, "HARNESS_ROOT", tmp_path)
    display.show_iteration_history()
    assert "No hay reports" in capsys.readouterr().out
    reports_dir = tmp_path / "db" / "iteration_reports"
    reports_dir.mkdir(parents=True)
    for i, ts in enumerate(["2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z"], 1):
        (reports_dir / f"report_2026010{i}_iter{i:04d}.json").write_text(
            json.dumps(_sample_report(timestamp=ts)), encoding="utf-8"
        )
    display.show_iteration_history(limit=1)
    out = capsys.readouterr().out
    assert "mostrando 1 de 2" in out and "!iteration history --all" in out
    row = display._format_history_row(
        1,
        {
            "timestamp": None, "bugs_found": 4, "bugs_critical": 2, "bugs_major": 1,
            "token_report": "legacy", "token_input": 10, "token_output": 3,
        },
    )
    assert "?" in row and "2C/1M/1m" in row and "~10in/~3out" in row


def test_display_diff_completo_y_vacio(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Muestra detalle completo con secciones y aviso sin reportes."""
    monkeypatch.setattr(display, "HARNESS_ROOT", tmp_path)
    display.show_iteration_diff(1)
    assert "No hay reports" in capsys.readouterr().out
    reports_dir = tmp_path / "db" / "iteration_reports"
    reports_dir.mkdir(parents=True)
    (reports_dir / "report_20260101_iter0001.json").write_text(
        json.dumps(_sample_report()), encoding="utf-8"
    )
    display.show_iteration_diff(1)
    out = capsys.readouterr().out
    assert "Bug Hunting" in out and "Security" in out and "Token Report" in out
    assert "Commit sugerido" in out and "Archivos (12)" in out and "y 2 mas" in out
    assert "raro: sin-porcentaje" in out


def test_display_token_report_legacy_y_commit_truncado(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Imprime tokens en formato legacy y recorta commit largo."""
    data = {
        "token_input": 100, "token_output": 40, "costo_estimado": 0.5,
        "routing_savings": 20, "skills_savings": 10, "token_report": "legacy",
        "commit_message_suggested": "feat: x\nsegunda linea\n" + "z" * 210,
        "files_changed": [],
    }
    display._print_token_report(data)
    display._print_commit(data)
    display._print_files(data)
    out = capsys.readouterr().out
    assert "~100 tokens" in out and "Ahorro routing: 20" in out
    assert "feat: x" in out and "truncated" in out


def test_reporting_save_json_y_metadata(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Guarda reporte JSON con token_report y arma metadata truncada."""
    monkeypatch.setattr(reporting, "HARNESS_ROOT", tmp_path)
    report = reporting.IterationReport(
        timestamp="2026-01-01T00:00:00Z", bugs_found=2, security_issues=1,
        token_report=reporting.TokenReport(
            tokens_input_total=100, tokens_output_total=50,
            costo_estimado_usd=0.1, eficiencia={"routing": "60%"},
        ),
        commit_message_suggested="x" * 600, files_changed=["a.py"], elapsed_seconds=0.5,
    )
    assert reporting._save_report_to_json(report) is True
    files = list((tmp_path / "db" / "iteration_reports").glob("report_*.json"))
    assert len(files) == 1
    payload = json.loads(files[0].read_text(encoding="utf-8"))
    assert payload["bugs_found"] == 2
    assert payload["token_report"]["tokens_input_total"] == 100
    meta = reporting._report_metadata(report, "id1")
    assert meta["id"] == "id1" and meta["token_input"] == 100
    assert len(meta["commit_message_suggested"]) == 500
    empty = reporting._report_metadata(reporting.IterationReport(), "id2")
    assert empty["token_input"] == 0 and empty["costo_estimado"] == pytest.approx(0.0)
    assert "Reporte guardado" in capsys.readouterr().out


def test_reporting_save_json_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Devuelve False y avisa si no puede escribir el JSON."""
    monkeypatch.setattr(reporting, "HARNESS_ROOT", tmp_path)

    def broken_open(*args: Any, **kwargs: Any) -> Any:
        raise OSError("disco lleno")

    monkeypatch.setattr(builtins, "open", broken_open)
    assert reporting._save_report_to_json(reporting.IterationReport()) is False
    assert "No se pudo guardar" in capsys.readouterr().out


def test_reporting_ensure_table_con_mocks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Crea la tabla de reportes usando lancedb y pyarrow simulados."""
    connected: list[str] = []
    created: list[tuple[str, object, str]] = []

    def connect(path: str) -> SimpleNamespace:
        connected.append(path)
        return SimpleNamespace(
            create_table=lambda name, schema, mode: created.append((name, schema, mode))
        )

    fake_lancedb = SimpleNamespace(connect=connect)
    fake_pa = SimpleNamespace(
        list_=lambda *a, **k: "list", float32=lambda: "f32",
        string=lambda: "str", int32=lambda: "i32", float64=lambda: "f64",
        schema=lambda fields: tuple(fields),
    )
    monkeypatch.setitem(sys.modules, "lancedb", fake_lancedb)
    monkeypatch.setitem(sys.modules, "pyarrow", fake_pa)
    reporting._ensure_reports_table(SimpleNamespace(_uri="db-uri"))
    assert connected == ["db-uri"]
    assert created[0][0] == "iteration_reports" and created[0][2] == "overwrite"
    reporting._ensure_reports_table(SimpleNamespace(_db_path=tmp_path))
    assert connected[-1] == str(tmp_path)


class _FakeTool:
    """Herramienta falsa con atributos publicos y execute configurable."""

    name = "demo"
    description = "descripcion demo"
    version = "1.2.3"

    def __init__(self, result: Any = "ok", exc: Exception | None = None) -> None:
        """Configura resultado o excepcion."""
        self.result = result
        self.exc = exc
        self.calls: list[dict[str, Any]] = []

    def execute(self, **kwargs: Any) -> Any:
        """Registra kwargs y devuelve resultado o lanza error."""
        self.calls.append(kwargs)
        if self.exc is not None:
            raise self.exc
        return self.result


class _FakeRegistry:
    """Registry falso para probar el CLI de tools sin descubrimiento."""

    def __init__(self) -> None:
        """Inicializa una herramienta demo."""
        self.tool = _FakeTool()
        self.tools: dict[str, _FakeTool] = {"demo": self.tool}
        self.discovered = 0

    def get(self, name: str) -> Any:
        """Devuelve la herramienta por nombre o None."""
        return self.tools.get(name)

    def list_tools(self) -> list[dict[str, str]]:
        """Lista metadata de herramientas registradas."""
        return [{"name": "demo", "description": "descripcion demo"}]

    def discover_all(self) -> int:
        """Simula redescubrimiento y devuelve cantidad."""
        self.discovered += 1
        return 1


def test_tools_parser_y_run_tool(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Parsea subcomandos y ejecuta herramientas con kwargs clave=valor."""
    parser = tools_mod._build_parser()
    parsed = parser.parse_args(["run", "demo", "a=1", "sinigual"])
    assert parsed.command == "run" and parsed.name == "demo"
    assert parsed.args == ["a=1", "sinigual"]
    fake = _FakeRegistry()
    monkeypatch.setattr(tools_mod, "registry", fake)
    tools_mod._run_tool("demo", ["a=1", "b=2", "sinigual"])
    assert fake.tool.calls == [{"a": "1", "b": "2"}]
    assert capsys.readouterr().out.strip() == "ok"
    tools_mod._run_tool("missing", [])
    assert "Not found: missing" in capsys.readouterr().out


def test_tools_run_tool_propaga_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un error de la herramienta se propaga sin silenciarse."""
    fake = _FakeRegistry()
    fake.tool.exc = RuntimeError("fallo")
    monkeypatch.setattr(tools_mod, "registry", fake)
    with pytest.raises(RuntimeError, match="fallo"):
        tools_mod._run_tool("demo", [])


def test_tools_main_subcomandos(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Cubre list, info, run, discover y ayuda del CLI de tools."""
    fake = _FakeRegistry()
    monkeypatch.setattr(tools_mod, "registry", fake)

    def run_cli(argv: list[str]) -> str:
        monkeypatch.setattr(sys, "argv", ["tools", *argv])
        tools_mod.main()
        return capsys.readouterr().out

    assert "demo" in run_cli(["list"])
    assert "Version: 1.2.3" in run_cli(["info", "demo"])
    assert "Not found: nope" in run_cli(["info", "nope"])
    out = run_cli(["run", "demo", "k=v"])
    assert out.strip() == "ok" and fake.tool.calls[-1] == {"k": "v"}
    assert "Discovered 1 tools" in run_cli(["discover"])
    assert "usage" in run_cli([]).lower()


def test_vulture_whitelist_modulo_publico() -> None:
    """El whitelist se importa y conserva docstring sin simbolos publicos."""
    assert vulture_whitelist.__doc__ and "vulture" in vulture_whitelist.__doc__.lower()
    public = [name for name in vars(vulture_whitelist) if not name.startswith("_")]
    assert set(public) <= {"annotations"}
    assert not [name for name in public if callable(getattr(vulture_whitelist, name))]
