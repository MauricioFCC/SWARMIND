"""Cobertura SP-21 grupo B parte 2: scripts de diagnostico y tooling.

Ejercita caminos feliz y error de check_ollama, cleanup, codegen,
compile_skills y dreaming_consolidate con tmp_path y monkeypatch.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests

from harness.scripts import check_ollama as co
from harness.scripts import cleanup as cl
from harness.scripts import codegen as cg
from harness.scripts import compile_skills as cs
from harness.scripts import dreaming_consolidate as dc


class _FakeResponse:
    """Respuesta HTTP falsa con status, payload y error de json programables."""

    def __init__(
        self, status_code: int = 200, payload: object = None,
        error: Exception | None = None,
    ) -> None:
        """Guarda status, payload y error opcional."""
        self.status_code = status_code
        self._payload = payload
        self._error = error

    def json(self) -> object:
        """Retorna el payload o lanza el error configurado."""
        if self._error is not None:
            raise self._error
        return self._payload


def test_check_ollama_cli_paths(monkeypatch) -> None:
    """CLI responde ok, falla por codigo, ausencia, timeout y OSError."""
    ok = SimpleNamespace(returncode=0, stdout="ollama version 0.5\n")
    monkeypatch.setattr(co.subprocess, "run", lambda *a, **k: ok)
    assert co._check_cli() is True
    bad = SimpleNamespace(returncode=1, stdout="")
    monkeypatch.setattr(co.subprocess, "run", lambda *a, **k: bad)
    assert co._check_cli() is False

    def _raise(exc: Exception):
        def _inner(*args, **kwargs):
            raise exc
        return _inner

    monkeypatch.setattr(co.subprocess, "run", _raise(FileNotFoundError("ollama")))
    assert co._check_cli() is False
    monkeypatch.setattr(
        co.subprocess, "run", _raise(co.subprocess.TimeoutExpired("ollama", 5))
    )
    assert co._check_cli() is False
    monkeypatch.setattr(co.subprocess, "run", _raise(OSError("boom")))
    assert co._check_cli() is False


def test_check_ollama_api_paths(monkeypatch, caplog) -> None:
    """API /v1: exito, ConnectionError, status invalido y JSON invalido."""
    payload = {"data": [{"id": "llama3", "size": 1048576}, {"name": "otro"}]}
    fake = _FakeResponse(200, payload)
    monkeypatch.setattr(requests, "get", lambda url, timeout=None: fake)
    with caplog.at_level("INFO", logger=co.logger.name):
        assert co._check_api() is True
    assert "MB" in caplog.text and "otro" in caplog.text

    def _boom(url, timeout=None):
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(requests, "get", _boom)
    assert co._check_api() is False
    monkeypatch.setattr(requests, "get", lambda url, timeout=None: _FakeResponse(500, {}))
    assert co._check_api() is False
    bad_json = _FakeResponse(200, error=ValueError("no-json"))
    monkeypatch.setattr(requests, "get", lambda url, timeout=None: bad_json)
    assert co._check_api() is False


def test_check_ollama_api_import_error_and_extract(monkeypatch) -> None:
    """Sin requests la API se reporta como OK; extrae data o lista vacia."""
    with monkeypatch.context() as ctx:
        ctx.setitem(sys.modules, "requests", None)
        assert co._check_api() is True
    assert co._extract_models({"data": [1, 2]}) == [1, 2]
    assert co._extract_models([]) == []
    assert co._extract_models({"otro": 1}) == []


def test_check_ollama_log_models_and_check(monkeypatch, caplog) -> None:
    """Log de modelos vacios y con tamano; check compone CLI y API."""
    with caplog.at_level("INFO", logger=co.logger.name):
        co._log_models([])
        assert "No hay modelos" in caplog.text
        co._log_models([{"id": "a", "size": 2097152}, {"name": "b"}])
        assert "a" in caplog.text and "2.0 MB" in caplog.text
    monkeypatch.setattr(co, "_check_cli", lambda: True)
    monkeypatch.setattr(co, "_check_api", lambda: True)
    assert co.check_ollama() is True
    monkeypatch.setattr(co, "_check_api", lambda: False)
    assert co.check_ollama() is False


def test_check_ollama_list_local_models(monkeypatch, caplog) -> None:
    """Lista ids por /v1/models y devuelve [] ante errores."""
    fake = _FakeResponse(200, {"data": [{"id": "a"}, {"name": "sin-id"}, {"id": "b"}]})
    monkeypatch.setattr(requests, "get", lambda url, timeout=None: fake)
    assert co.list_local_models() == ["a", "b"]
    monkeypatch.setattr(requests, "get", lambda url, timeout=None: _FakeResponse(503, {}))
    assert co.list_local_models() == []

    def _boom(url, timeout=None):
        raise requests.Timeout("lento")

    monkeypatch.setattr(requests, "get", _boom)
    with caplog.at_level("WARNING", logger=co.logger.name):
        assert co.list_local_models() == []
    assert "check_ollama" in caplog.text


def test_check_ollama_main_exit_codes(monkeypatch) -> None:
    """main retorna 0 si disponible y 1 si no."""
    monkeypatch.setattr(co, "check_ollama", lambda: True)
    assert co.main() == 0
    monkeypatch.setattr(co, "check_ollama", lambda: False)
    assert co.main() == 1


def test_cleanup_size_str_and_finders(tmp_path: Path, monkeypatch) -> None:
    """Formatea tamanos y encuentra caches, temporales y antiguos."""
    assert cl._size_str(512) == "512.0 B"
    assert cl._size_str(2048) == "2.0 KB"
    assert cl._size_str(1024 ** 3) == "1.0 GB"
    assert cl._size_str(1024 ** 5) == "1024.0 GB"
    monkeypatch.setattr(cl, "ROOT", tmp_path)
    cache = tmp_path / "__pycache__"
    cache.mkdir()
    (cache / "a.pyc").write_text("x", encoding="utf-8")
    tmp_file = tmp_path / "b.tmp"
    tmp_file.write_text("x", encoding="utf-8")
    old = tmp_path / "viejo.txt"
    old.write_text("x", encoding="utf-8")
    aged_ts = time.time() - 3 * 86400
    os.utime(old, (aged_ts, aged_ts))
    assert cl._find_cached_dirs() == [cache]
    assert tmp_file in cl._find_temp_patterns()
    assert cl._find_aged_files(1) == [old]


def test_cleanup_dry_run_then_real(tmp_path: Path, monkeypatch, caplog) -> None:
    """Dry-run no muta; ejecucion real elimina cache y temporales."""
    monkeypatch.setattr(cl, "ROOT", tmp_path)
    cache = tmp_path / "__pycache__"
    cache.mkdir()
    (cache / "a.pyc").write_text("datos", encoding="utf-8")
    tmp_file = tmp_path / "b.tmp"
    tmp_file.write_text("datos", encoding="utf-8")
    with caplog.at_level("INFO", logger=cl.logger.name):
        dry = cl.cleanup(dry_run=True)
        assert dry == {"dirs_removed": 0, "files_removed": 0, "bytes_freed": 0}
        cl._log_cleanup_summary(True, dry)
        assert "Would remove" in caplog.text
    assert cache.exists() and tmp_file.exists()
    real = cl.cleanup(dry_run=False)
    assert real["dirs_removed"] == 1 and real["files_removed"] >= 1
    assert real["bytes_freed"] > 0
    assert not cache.exists() and not tmp_file.exists()
    with caplog.at_level("INFO", logger=cl.logger.name):
        cl._log_cleanup_summary(False, real)
    assert "Removed" in caplog.text


def test_cleanup_aged_and_main(tmp_path: Path, monkeypatch, caplog) -> None:
    """Elimina archivos antiguos con aged_days y main despacha flags."""
    monkeypatch.setattr(cl, "ROOT", tmp_path)
    old = tmp_path / "viejo.txt"
    old.write_text("abc", encoding="utf-8")
    aged_ts = time.time() - 5 * 86400
    os.utime(old, (aged_ts, aged_ts))
    stats = cl.cleanup(cache=False, temp=False, aged_days=2)
    assert stats["files_removed"] == 1 and not old.exists()
    cache = tmp_path / "__pycache__"
    cache.mkdir()
    (cache / "x.pyc").write_text("x", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["cleanup.py", "--dry-run", "--cache-only"])
    with caplog.at_level("INFO", logger=cl.logger.name):
        cl.main()
    assert cache.exists()
    monkeypatch.setattr(sys, "argv", ["cleanup.py", "--temp-only"])
    cl.main()
    assert cache.exists()


def _gen_args(**overrides: object) -> argparse.Namespace:
    """Construye Namespace de codegen con defaults utiles."""
    base: dict[str, object] = {
        "template": "rust-cli",
        "name": "mytool",
        "title": None,
        "description": "",
        "dir": None,
    }
    base.update(overrides)
    return argparse.Namespace(**base)


def test_codegen_list_and_generate(tmp_path: Path, capsys) -> None:
    """Lista templates y genera archivos formateados en salida."""
    cg.cmd_list()
    out = capsys.readouterr().out
    assert "rust-cli" in out and "ts-react" in out
    args = _gen_args(dir=str(tmp_path / "salida"), description="demo cli")
    cg.cmd_generate(args)
    cargo = tmp_path / "salida" / "Cargo.toml"
    main_rs = tmp_path / "salida" / "src" / "main.rs"
    assert cargo.exists() and main_rs.exists()
    assert "mytool" in cargo.read_text(encoding="utf-8")
    assert "demo cli" in main_rs.read_text(encoding="utf-8")


def test_codegen_all_templates_and_unknown(tmp_path: Path) -> None:
    """Genera cada plantilla disponible y falla con nombre desconocido."""
    for tmpl in ("go-api", "python-fastapi", "ts-react"):
        out = tmp_path / tmpl
        args = _gen_args(template=tmpl, dir=str(out), name="orders", title="T")
        cg.cmd_generate(args)
        assert any(out.iterdir())
    with pytest.raises(SystemExit):
        cg.cmd_generate(_gen_args(template="inexistente"))


def test_codegen_main_list_and_generate(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """main con 'list' lista; con template genera en --dir."""
    monkeypatch.setattr(sys, "argv", ["codegen.py", "list"])
    cg.main()
    assert "Available templates:" in capsys.readouterr().out
    out = tmp_path / "cli"
    monkeypatch.setattr(
        sys, "argv",
        ["codegen.py", "rust-cli", "--name", "abc", "--dir", str(out)],
    )
    cg.main()
    assert (out / "Cargo.toml").exists()


def test_compile_skills_find_and_minify(tmp_path: Path) -> None:
    """Encuentra dirs con SKILL.md y minifica preservando secciones."""
    base = tmp_path / "skills"
    (base / "rol").mkdir(parents=True)
    (base / "rol" / "SKILL.md").write_text("# x", encoding="utf-8")
    (base / "vacio").mkdir()
    assert cs.find_skill_dirs(base) == [base / "rol"]
    assert cs.find_skill_dirs(tmp_path / "no-existe") == []
    check = chr(0x2705)
    sample = (
        "---\nname: demo\ndescription: d\nversion: 1\n---\n"
        "# Titulo\nprosa que se omite\n## Pasos\n- [ ] hacer\n{{ var }}\n"
        "```mermaid\ngraph TD\na-->b\n```\n"
        "```python\nline1\nline2\nline3\nline4\n```\n"
        f"linea suelta\n{check} ok\n"
    )
    result = cs.minify_skill(sample)
    assert "name: demo" in result and "description: d" in result
    assert "version: 1" not in result and "prosa que se omite" not in result
    assert "## Pasos" in result and "- [ ] hacer" in result
    assert "{{ var }}" in result and "graph TD" not in result
    assert "line3" in result and "line4" not in result and check in result


def test_compile_skills_helpers_stats_and_blank_lines() -> None:
    """Estadisticas de tokens y deduplicacion de lineas en blanco."""
    assert cs._dedupe_skill_blank_lines(["a", "", "", "b", "", ""]) == [
        "a", "", "b", "",
    ]
    original = "x" * 40
    minified = "x" * 20
    tokens = cs._token_stats(original, minified)
    assert tokens == (10, 5, 50)
    assert cs._token_stats("", "") == (0, 0, 0)
    assert cs._is_skill_structural_line("## Seccion") is True
    assert cs._is_skill_structural_line("texto normal") is False


def test_compile_skills_compile_skill_modes(tmp_path: Path, monkeypatch) -> None:
    """compile_skill escribe .min.md, respeta dry-run y omite sin fuente."""
    monkeypatch.setattr(cs, "PROJECT_ROOT", tmp_path)
    skill_dir = tmp_path / "rol"
    skill_dir.mkdir()
    assert cs.compile_skill(skill_dir) is None
    (skill_dir / "SKILL.md").write_text(
        "---\nname: rol\ndescription: d\n---\n## Pasos\n- [ ] uno\n",
        encoding="utf-8",
    )
    dst = cs.compile_skill(skill_dir, dry_run=True)
    assert dst == skill_dir / "SKILL.min.md" and not dst.exists()
    written = cs.compile_skill(skill_dir, dry_run=False)
    assert written == dst and dst.exists()
    assert "## Pasos" in dst.read_text(encoding="utf-8")


def test_compile_skills_select_and_compile_dirs(
    tmp_path: Path, monkeypatch
) -> None:
    """Selecciona por rol, compila en lote y resume el resultado."""
    monkeypatch.setattr(cs, "SKILLS_DIR", tmp_path)
    monkeypatch.setattr(cs, "PROJECT_ROOT", tmp_path)
    rol = tmp_path / "rol"
    rol.mkdir()
    (rol / "SKILL.md").write_text("## Pasos\n- [ ] uno\n", encoding="utf-8")
    monkeypatch.setattr(cs, "find_skill_dirs", lambda: [rol])
    assert cs._select_skill_dirs("") == [rol]
    assert cs._select_skill_dirs("rol") == [rol]
    assert cs._select_skill_dirs("ausente") is None
    compiled, total_original, total_minified = cs._compile_skill_dirs([rol], False)
    assert compiled == 1 and total_original > 0 and total_minified > 0
    cs._log_compile_summary(compiled, total_original, total_minified, False)
    cs._log_compile_summary(0, 0, 0, True)


def test_compile_skills_cli_main(tmp_path: Path, monkeypatch) -> None:
    """CLI compila en dry-run y luego escribe minificados."""
    monkeypatch.setattr(cs, "SKILLS_DIR", tmp_path)
    monkeypatch.setattr(cs, "PROJECT_ROOT", tmp_path)
    rol = tmp_path / "rol"
    rol.mkdir()
    (rol / "SKILL.md").write_text("## Pasos\n- [ ] uno\n", encoding="utf-8")
    monkeypatch.setattr(cs, "find_skill_dirs", lambda: [rol])
    monkeypatch.setattr(sys, "argv", ["compile_skills.py", "--dry-run"])
    cs.main()
    assert not (rol / "SKILL.min.md").exists()
    monkeypatch.setattr(sys, "argv", ["compile_skills.py", "--role", "rol"])
    cs.main()
    assert (rol / "SKILL.min.md").exists()
    parsed = cs._build_parser().parse_args(["--dry-run"])
    assert parsed.dry_run is True


def test_dreaming_demo_and_parser(capsys) -> None:
    """Demo imprime resultado sintetico y el parser define defaults."""
    entries = dc._demo_entries()
    assert len(entries) == 3 and all("key" in e for e in entries)
    dc._demo()
    out = capsys.readouterr().out
    assert "DEMO - Entradas origen: 3" in out and "api_auth" in out
    args = dc._build_parser().parse_args([])
    assert args.demo is False and args.similarity == pytest.approx(0.85)
    assert args.max_age_days == 90 and args.source is None


def test_dreaming_missing_source_exits(tmp_path: Path) -> None:
    """Fuente inexistente sale con SystemExit(1)."""
    args = dc._build_parser().parse_args([str(tmp_path / "ausente")])
    with pytest.raises(SystemExit) as excinfo:
        dc._run_consolidation(args)
    assert excinfo.value.code == 1


def _sample_entries() -> list[dict[str, object]]:
    """Entradas canonicas deduplicables para consolidar por directorio."""
    base: dict[str, object] = {
        "content": "texto corto",
        "reference_count": 1,
        "age_days": 1,
    }
    first = {**base, "key": "a", "updated_at": "2026-12-20T00:00:00Z"}
    second = {**base, "key": "b", "updated_at": "2026-12-21T00:00:00Z"}
    return [first, second]


def test_dreaming_consolidate_dir(tmp_path: Path, capsys) -> None:
    """Consolida JSON de un directorio y escribe el destino indicado."""
    source = tmp_path / "sesiones"
    source.mkdir()
    (source / "s1.json").write_text(
        json.dumps(_sample_entries()), encoding="utf-8"
    )
    dest = tmp_path / "salida"
    args = dc._build_parser().parse_args(
        [str(source), "--dest", str(dest), "--similarity", "0.9"]
    )
    dc._run_consolidation(args)
    out = capsys.readouterr().out
    assert "Origen:" in out and "Consolidadas:" in out
    assert list(dest.glob("*.json"))


def test_dreaming_main_demo(tmp_path: Path, monkeypatch, capsys) -> None:
    """main con --demo imprime la demostracion sintetica."""
    monkeypatch.setattr(sys, "argv", ["dreaming_consolidate.py", "--demo"])
    dc.main()
    assert "DEMO - Entradas origen" in capsys.readouterr().out
