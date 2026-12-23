"""Cobertura SP-21 grupo C parte 2: fases 1, 2 y 3 del pipeline.

Ejercita scanners de bugs, seguridad y documentacion con archivos temporales
y mocks; no modifica el repositorio real.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from harness.scripts.end_of_iteration import (
    phase1_bugs,
    phase2_security,
    phase3_docs,
    reporting,
)


def _bug_file(tmp_path: Path) -> Path:
    """Crea archivo temporal con varios problemas detectables."""
    path = tmp_path / "bug.py"
    path.write_text("print('hola')\n", encoding="utf-8")
    return path


def test_reporting_lancedb_insert(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Inserta reporte en LanceDB simulado con vector y metadata."""
    inserted: list[tuple[str, object, list[dict[str, Any]]]] = []

    class FakeStore:
        """Store falso de LanceDB con insercion en memoria."""

        def __init__(self) -> None:
            """Guarda uri temporal."""
            self._uri = str(tmp_path)

        def list_collections(self) -> list[str]:
            """Reporta la coleccion ya existente."""
            return ["iteration_reports"]

        def insert(self, name: str, vector: object, metadata: list[dict[str, Any]]) -> None:
            """Registra la insercion."""
            inserted.append((name, vector, metadata))

    monkeypatch.setitem(
        sys.modules, "harness.memory_rag.lance_vector_store",
        SimpleNamespace(LanceVectorStore=FakeStore),
    )
    report = reporting.IterationReport(timestamp="t")
    assert reporting._save_report_to_lancedb(report) is True
    assert inserted and inserted[0][0] == "iteration_reports"
    assert inserted[0][1].shape == (1, 384)
    assert inserted[0][2][0]["timestamp"] == "t"


def test_reporting_lancedb_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """Devuelve False ante error del store LanceDB."""
    class BrokenStore:
        """Store falso que falla siempre."""

        def __init__(self) -> None:
            """Inicializa uri ficticia."""
            self._uri = "memory://roto"

        def list_collections(self) -> list[str]:
            """Simula caida del motor."""
            raise RuntimeError("db caida")

    monkeypatch.setitem(
        sys.modules, "harness.memory_rag.lance_vector_store",
        SimpleNamespace(LanceVectorStore=BrokenStore),
    )
    assert reporting._save_report_to_lancedb(reporting.IterationReport()) is False


def test_phase1_scanners_basicos() -> None:
    """Detecta except silencioso, prints, credenciales, marcadores e imports salvajes."""
    silent = ["try:", "    x()", "except: pass"]
    found = phase1_bugs._scan_silent_except(silent, "a.py")
    assert len(found) == 1 and found[0].severity == "critical" and found[0].auto_fixable
    prints = phase1_bugs._scan_print_statements(
        ["print('x')", "  print(y)", "logging.info('z')"], "a.py"
    )
    assert len(prints) == 2 and prints[0].category == "print_stmt"
    key_head = "api_" + "key"
    creds = [
        key_head + " = 'abcdefghijklmnop1234'",
        "pass" + "word = 'abcdefgh'",
        "to" + 'ken = "abcdefghijklmnop"',
        "# " + key_head + " = 'abcdefghijklmnop1234'",
    ]
    cred_find = phase1_bugs._scan_hardcoded_creds(creds, "a.py")
    assert len(cred_find) == 3 and all(f.severity == "critical" for f in cred_find)
    marker = "TO" + "DO"
    todo = phase1_bugs._scan_todo_fixme(
        [f"valor = 1  # {marker}: revisar", "FIXME_CONST = 1", f"# {marker} oculto"],
        "a.py",
    )
    assert {f.category for f in todo} == {"unresolved_todo", "marker_fixme"}
    wild = phase1_bugs._scan_wildcard_import(["from os import *", "import os"], "a.py")
    assert len(wild) == 1 and wild[0].category == "wildcard_import"


def test_phase1_ast_docs_y_type_hints(tmp_path: Path) -> None:
    """Detecta funciones y clases sin docstring y funciones sin type hints."""
    path = tmp_path / "mod.py"
    path.write_text(
        "def sin_doc(x):\n    return x\n\n"
        "async def async_ok(x: int) -> int:\n    '''Doc.'''\n    return x\n\n"
        "class SinDoc:\n    pass\n\n"
        "def __dunder__():\n    pass\n",
        encoding="utf-8",
    )
    docs = phase1_bugs._scan_missing_docstrings([], str(path))
    assert [f.category for f in docs].count("missing_docstring") == 3
    assert any("SinDoc" in f.message for f in docs)
    hints = phase1_bugs._scan_missing_type_hints([], str(path))
    assert len(hints) == 1 and hints[0].category == "missing_type_hint"
    assert "sin_doc" in hints[0].message


def test_phase1_ast_args_returns_y_tipos(tmp_path: Path) -> None:
    """Valida argumentos variadicos, hints completos y retornos inconsistentes."""
    path = tmp_path / "mod.py"
    path.write_text(
        "def inconsistente(flag: bool) -> int | None:\n"
        "    '''Doc.'''\n"
        "    if flag:\n"
        "        return 1\n"
        "    return\n\n"
        "def completo(x: int, *args: int, **kwargs: str) -> None:\n"
        "    '''Doc.'''\n"
        "    return None\n",
        encoding="utf-8",
    )
    tree = ast.parse(path.read_text(encoding="utf-8"))
    funcs = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    completo = next(n for n in funcs if n.name == "completo")
    assert len(phase1_bugs._all_function_args(completo)) == 3
    assert phase1_bugs._has_complete_type_hints(completo) is True
    assert phase1_bugs._scan_missing_type_hints([], str(path)) == []
    returns = phase1_bugs._scan_inconsistent_returns([], str(path))
    assert len(returns) == 1 and returns[0].category == "inconsistent_return"


def test_phase1_long_files_y_scan_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Marca archivos largos y ejecuta todos los escaneres sobre un archivo."""
    monkeypatch.setattr(
        phase1_bugs, "_load_config", lambda: {"bug_hunting": {"max_file_lines": 2}}
    )
    largo = tmp_path / "largo.py"
    largo.write_text("a = 1\nb = 2\nc = 3\n", encoding="utf-8")
    long_find = phase1_bugs._scan_long_files([str(largo), str(tmp_path / "missing.py")])
    assert len(long_find) == 1 and long_find[0].category == "long_file"
    assert long_find[0].line == 0
    findings = phase1_bugs._scan_file_bugs(str(_bug_file(tmp_path)))
    assert any(f.category == "print_stmt" for f in findings)
    assert phase1_bugs._scan_file_bugs(str(tmp_path / "missing.py")) == []


def test_phase1_select_files_y_scan_for_bugs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Selecciona archivos cambiados o camina el directorio aplicando excludes."""
    monkeypatch.setattr(phase1_bugs, "PROJECT_ROOT", tmp_path)
    (tmp_path / "a.py").write_text(
        "from os import *\nprint('x')\ntry:\n    pass\nexcept: pass\n", encoding="utf-8"
    )
    (tmp_path / "b.txt").write_text("x", encoding="utf-8")
    skip = tmp_path / "skip"
    skip.mkdir()
    (skip / "c.py").write_text("from os import *\n", encoding="utf-8")
    selected = phase1_bugs._select_scan_files(
        ".", ["a.py", "b.txt", "skip/c.py", "missing.py"], ["skip"]
    )
    assert selected == [str(tmp_path / "a.py")]
    walked = phase1_bugs._select_scan_files(".", None, ["skip"])
    assert sorted(Path(p).name for p in walked) == ["a.py"]
    monkeypatch.setattr(
        phase1_bugs,
        "_load_config",
        lambda: {"bug_hunting": {"exclude_patterns": ["skip"], "max_file_lines": 100}},
    )
    bugs = phase1_bugs.scan_for_bugs(directory=".", changed_files=["a.py"])
    assert bugs[0].severity == "critical"
    assert {"silent_except", "wildcard_import", "print_stmt"} <= {f.category for f in bugs}


def test_phase1_fix_silent_except_dry_run_y_real(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Auto-corrige except: pass en dry-run y de forma real."""
    monkeypatch.setattr(phase1_bugs, "PROJECT_ROOT", tmp_path)
    target = tmp_path / "fix.py"
    target.write_text("try:\n    x()\nexcept: pass\n", encoding="utf-8")
    bug = phase1_bugs.BugFinding(
        file="fix.py", line=3, severity="critical", category="silent_except",
        message="m", auto_fixable=True,
    )
    phase1_bugs.auto_fix_bugs([bug], dry_run=True)
    assert bug.status == "fixed (dry-run)"
    assert "except: pass" in target.read_text(encoding="utf-8")
    phase1_bugs.auto_fix_bugs([bug], dry_run=False)
    assert bug.status == "fixed"
    assert "except Exception:" in target.read_text(encoding="utf-8")


def test_phase1_fix_guards_y_review(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Marca needs_review si falta archivo o linea y para bugs no auto-fixables."""
    monkeypatch.setattr(phase1_bugs, "PROJECT_ROOT", tmp_path)
    missing = phase1_bugs.BugFinding(
        file="no.py", line=1, severity="major", category="silent_except",
        message="m", auto_fixable=True,
    )
    phase1_bugs.auto_fix_bugs([missing])
    assert missing.status == "needs_review"
    target = tmp_path / "corto.py"
    target.write_text("x = 1\n", encoding="utf-8")
    out_line = phase1_bugs.BugFinding(
        file="corto.py", line=99, severity="major", category="silent_except",
        message="m", auto_fixable=True,
    )
    manual = phase1_bugs.BugFinding(
        file="corto.py", line=1, severity="minor", category="print_stmt",
        message="m", auto_fixable=False,
    )
    phase1_bugs.auto_fix_bugs([out_line, manual])
    assert out_line.status == "needs_review" and manual.status == "needs_review"


def test_phase2_secret_patterns_masking() -> None:
    """Detecta secretos, omite comentarios y enmascara coincidencias largas."""
    patterns = ["sk-[a-zA-Z0-9]{20,}", "abc"]
    secret = "sk-" + "a" * 24
    lines = [f"clave = '{secret}'", f"# {secret}", f'"""{secret}"""', "abc"]
    findings = phase2_security._scan_secret_patterns(lines, "a.py", patterns)
    assert len(findings) == 2 and all(f.severity == "critical" for f in findings)
    assert "..." in findings[0].message
    assert findings[1].message.endswith("abc")


def test_phase2_dangerous_y_http_urls() -> None:
    """Detecta funciones peligrosas y URLs HTTP no locales."""
    lines = [
        "eval('x')", "exec('y')", "__import__('os')", "run(cmd, shell=True)",
        "pickle.load(f)", "os.system('ls')", "# eval('x')",
        "url = 'http://example.com/x'", "url2 = 'http://localhost:8000'",
        "url3 = 'https://seguro.example'", "url4 = 'http://127.0.0.1:5000'",
    ]
    danger = phase2_security._scan_dangerous_functions(lines, "a.py")
    assert [f.category for f in danger] == [
        "eval", "exec", "__import__", "shell_true", "pickle_load", "os_system",
    ]
    assert danger[0].severity == "critical" and danger[1].severity == "major"
    urls = phase2_security._scan_http_urls(lines, "a.py")
    assert len(urls) == 1 and urls[0].category == "http_url"
    assert "example.com" in urls[0].message


def test_phase2_select_y_security_scan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Selecciona archivos, escanea secretos/peligros/URLs y ordena severidad."""
    monkeypatch.setattr(phase2_security, "PROJECT_ROOT", tmp_path)
    secret = "sk-" + "b" * 24
    bad = tmp_path / "bad.py"
    bad.write_text(
        f"clave = '{secret}'\nurl = 'http://example.com'\neval('x')\n",
        encoding="utf-8",
    )
    (tmp_path / "nota.txt").write_text("x", encoding="utf-8")
    selected = phase2_security._select_security_files(
        ".", ["bad.py", "nota.txt", "no.py"], ["__pycache__"]
    )
    assert selected == [str(bad)]
    per_file = phase2_security._scan_file_security(str(bad), ["sk-[a-zA-Z0-9]{20,}"])
    assert {f.category for f in per_file} == {"hardcoded_secret", "eval", "http_url"}
    assert phase2_security._scan_file_security(str(tmp_path / "missing.py"), []) == []
    monkeypatch.setattr(
        phase2_security,
        "_load_config",
        lambda: {
            "security": {"secret_patterns": ["sk-[a-zA-Z0-9]{20,}"]},
            "bug_hunting": {"exclude_patterns": ["__pycache__"]},
        },
    )
    findings = phase2_security.security_scan(directory=".", changed_files=["bad.py"])
    assert findings[0].severity == "critical"
    assert {f.category for f in findings} == {"hardcoded_secret", "eval", "http_url"}


def test_phase3_stale_y_review_dir(capsys: pytest.CaptureFixture[str]) -> None:
    """Crea items stale y marca directorios que requieren revision manual."""
    item = phase3_docs._stale_item("mod/", "docs/", "mensaje")
    assert item.staleness_type == "outdated" and item.message == "mensaje"
    stale: list[Any] = []
    code = phase3_docs._check_review_dir(
        ["harness/model_router/a.py"], stale, "harness/model_router/",
        "harness/README.md", "msg", "REVIEW linea",
    )
    assert code == 1 and len(stale) == 1 and stale[0].docs_path == "harness/README.md"
    assert "REVIEW linea" in capsys.readouterr().out
    assert phase3_docs._check_review_dir(
        ["harness/otro/a.py"], stale, "harness/model_router/", "README", "m", "r"
    ) == 0


def test_phase3_agent_docs_y_memory_rag_dry(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Marca AGENTS.md stale si cambian agentes y simula regeneracion en dry-run."""
    stale: list[Any] = []
    assert phase3_docs._check_agent_docs([], stale) == 0
    changed = [f".opencode/agents/a{i}.md" for i in range(6)]
    assert phase3_docs._check_agent_docs(changed, stale) == 1
    assert stale[-1].docs_path == "harness/AGENTS.md"
    out = capsys.readouterr().out
    assert "Agentes modificados" in out and "a0" in out and "a4" in out
    rag_stale: list[Any] = []
    assert phase3_docs._check_memory_rag([], rag_stale, dry_run=True) == 0
    rag = ["harness/memory_rag/x.py"]
    assert phase3_docs._check_memory_rag(rag, rag_stale, dry_run=True) == 0
    assert rag_stale and "DRY-RUN" in capsys.readouterr().out


def test_phase3_regenerate_llms_mock_y_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Regenera llms.txt con generador simulado y captura errores."""
    calls: list[str] = []
    fake = SimpleNamespace(generate_llms_txt=lambda: calls.append("ok"))
    monkeypatch.setitem(sys.modules, "harness.scripts.generate_llms_txt", fake)
    assert phase3_docs._regenerate_llms(False) == 1
    assert calls == ["ok"] and "OK" in capsys.readouterr().out

    def boom() -> None:
        raise RuntimeError("fallo generador")

    fake_err = SimpleNamespace(generate_llms_txt=boom)
    monkeypatch.setitem(sys.modules, "harness.scripts.generate_llms_txt", fake_err)
    assert phase3_docs._regenerate_llms(False) == 0
    assert "No se pudo regenerar" in capsys.readouterr().out
    assert phase3_docs._regenerate_llms(True) == 0
    assert "DRY-RUN" in capsys.readouterr().out


def test_phase3_check_and_update_docs_completo(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Resume staleness y actualizaciones para todas las rutas cambiadas."""
    assert phase3_docs.check_and_update_docs([]) == ([], 0)
    changed = [
        "harness/memory_rag/a.py", "harness/model_router/b.py",
        "harness/orchestrator/c.py", ".opencode/agents/x.md",
        "harness/otro/d.py",
    ]
    stale, updated = phase3_docs.check_and_update_docs(changed, dry_run=True)
    assert len(stale) == 4 and updated == 3
    assert {s.module_path for s in stale} == {
        "harness/memory_rag/", "harness/model_router/",
        "harness/orchestrator/", ".opencode/agents/",
    }
    out = capsys.readouterr().out
    assert "DRY-RUN" in out and "model_router/" in out and "orchestrator/" in out
