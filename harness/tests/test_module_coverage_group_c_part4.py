"""Cobertura SP-21 grupo C parte 4: pipelines y entry point CLI.

Ejercita modos completo, rapido, auto, pre-commit y watch con mocks; no
ejecuta git real ni escribe reportes en el repositorio.
"""
from __future__ import annotations

import builtins
import subprocess
from types import SimpleNamespace
from typing import Any

import pytest

from harness.scripts.end_of_iteration import config, pipelines


def _args(**overrides: Any) -> SimpleNamespace:
    """Crea un namespace compatible con parse_args para main."""
    base: dict[str, Any] = {
        "report": False, "quick": False, "auto": False, "pre_commit": False,
        "watch": False, "skip_bugs": False, "skip_security": False,
        "skip_docs": False, "dry_run": False,
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def test_pipelines_print_changed_files(capsys: pytest.CaptureFixture[str]) -> None:
    """Imprime modo dry-run y resumen de archivos con truncado a 10."""
    files = [f"f{i}.py" for i in range(12)]
    pipelines._print_changed_files(files, dry_run=True)
    out = capsys.readouterr().out
    assert "DRY-RUN" in out and "Archivos cambiados: 12" in out
    assert "... y 2 mas" in out and "f10.py" not in out
    pipelines._print_changed_files([], dry_run=False)
    out2 = capsys.readouterr().out
    assert "Archivos cambiados: 0" in out2 and "DRY-RUN" not in out2


def test_pipelines_build_context() -> None:
    """Construye contexto compartido con todas las claves esperadas."""
    report = config.IterationReport()
    ctx = pipelines._build_pipeline_context(
        report, ["a.py"], True, False, True, True, False
    )
    assert ctx["report"] is report and ctx["changed_files"] == ["a.py"]
    assert ctx["skip_bugs"] is True and ctx["skip_security"] is False
    assert ctx["skip_docs"] is True and ctx["dry_run"] is True
    assert ctx["auto_commit"] is False and ctx["bugs"] == []
    assert ctx["sec_findings"] == [] and ctx["docs_stale"] == []
    assert ctx["token_rep"] is None


def test_pipelines_run_pipeline_guarda_reportes(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Ejecuta pipeline completo simulado y persiste el reporte."""
    changed = ["harness/a.py"]
    monkeypatch.setattr(pipelines, "_get_changed_files_since_last_commit", lambda: changed)

    def fake_recursive(phases_list: Any, index: int, context: dict[str, Any]) -> dict[str, Any]:
        context["report"].bugs_found = 3
        return context

    monkeypatch.setattr(pipelines, "run_pipeline_recursive", fake_recursive)
    saved: list[tuple[str, Any]] = []
    monkeypatch.setattr(
        pipelines, "_save_report_to_json", lambda r: saved.append(("json", r)) or True
    )
    monkeypatch.setattr(
        pipelines, "_save_report_to_lancedb", lambda r: saved.append(("lancedb", r)) or False
    )
    report = pipelines.run_pipeline(dry_run=True)
    assert report.files_changed == changed and report.bugs_found == 3
    assert report.timestamp and report.elapsed_seconds >= 0
    assert [kind for kind, _ in saved] == ["json", "lancedb"]
    assert "Pipeline completado" in capsys.readouterr().out


def test_pipelines_run_pipeline_fallback_uncommitted(monkeypatch: pytest.MonkeyPatch) -> None:
    """Usa archivos no commiteados si no hay cambios desde el ultimo commit."""
    monkeypatch.setattr(pipelines, "_get_changed_files_since_last_commit", list)
    monkeypatch.setattr(pipelines, "_get_git_uncommitted", lambda: ["harness/b.py"])
    monkeypatch.setattr(pipelines, "run_pipeline_recursive", lambda p, i, ctx: ctx)
    monkeypatch.setattr(pipelines, "_save_report_to_json", lambda r: True)
    monkeypatch.setattr(pipelines, "_save_report_to_lancedb", lambda r: False)
    report = pipelines.run_pipeline()
    assert report.files_changed == ["harness/b.py"]


def test_pipelines_quick_blocked(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Modo rapido filtra staged, reporta criticos y devuelve blocked."""
    staged = ["harness/a.py", "harness/db/x.py", "__pycache__/a.pyc", ".git/HEAD", "otro.txt"]
    monkeypatch.setattr(pipelines, "_get_staged_files", lambda: staged)
    crit = SimpleNamespace(severity="critical", file="a.py", line=1, message="c")
    major = SimpleNamespace(severity="major", file="b.py", line=2, message="m")
    minor = SimpleNamespace(severity="minor", file="c.py", line=3, message="n")
    captured: list[list[str]] = []

    def fake_scan(directory: str, changed_files: list[str]) -> list[Any]:
        captured.append(changed_files)
        return [crit, major, minor]

    monkeypatch.setattr(pipelines, "scan_for_bugs", fake_scan)
    monkeypatch.setattr(pipelines, "auto_fix_bugs", lambda bugs, dry_run: bugs)
    monkeypatch.setattr(
        "harness.scripts.end_of_iteration.phase4_tokens._estimate_tokens_from_git",
        lambda: config.TokenReport(tokens_input_total=100, tokens_output_total=20),
    )
    result = pipelines.run_quick_pipeline()
    assert result["status"] == "blocked" and result["criticals"] == 1
    assert result["bugs"] == 3 and captured == [["harness/a.py", "otro.txt"]]
    assert "Criticals encontrados" in capsys.readouterr().out


def test_pipelines_quick_ok_y_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    """Modo rapido sin criticos devuelve ok y usa uncommitted si no hay staging."""
    monkeypatch.setattr(pipelines, "_get_staged_files", list)
    monkeypatch.setattr(pipelines, "_get_git_uncommitted", lambda: ["harness/ok.py"])
    seen: list[list[str]] = []
    monkeypatch.setattr(
        pipelines, "scan_for_bugs",
        lambda directory, changed_files: seen.append(changed_files) or [],
    )
    monkeypatch.setattr(pipelines, "auto_fix_bugs", lambda bugs, dry_run: bugs)
    monkeypatch.setattr(
        "harness.scripts.end_of_iteration.phase4_tokens._estimate_tokens_from_git",
        lambda: config.TokenReport(),
    )
    result = pipelines.run_quick_pipeline()
    assert result["status"] == "ok" and result["criticals"] == 0
    assert result["bugs"] == 0 and seen == [["harness/ok.py"]]


def test_pipelines_clean_commit_message() -> None:
    """Elimina comentarios y lineas vacias; usa mensaje por defecto si queda vacio."""
    raw = "# comentario\nfeat: x\n\n# otro\n\ncuerpo\n"
    assert pipelines._clean_commit_message(raw) == "feat: x\ncuerpo"
    assert pipelines._clean_commit_message("# solo\n\n") == "chore: actualizacion automatica"


def test_pipelines_auto_push(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Pregunta por push, lo ejecuta si confirma y maneja fallo y EOF."""
    calls: list[list[str]] = []
    monkeypatch.setattr(builtins, "input", lambda prompt: "y")

    def run_ok(cmd: list[str], **kwargs: Any) -> SimpleNamespace:
        calls.append(list(cmd))
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", run_ok)
    pipelines._auto_push()
    assert calls == [["git", "push"]] and "Push exitoso" in capsys.readouterr().out
    monkeypatch.setattr(
        subprocess, "run",
        lambda cmd, **k: SimpleNamespace(returncode=1, stdout="", stderr="rechazado"),
    )
    pipelines._auto_push()
    assert "Push fallo" in capsys.readouterr().out

    def eof(prompt: str) -> str:
        raise EOFError

    calls.clear()
    monkeypatch.setattr(builtins, "input", eof)
    pipelines._auto_push()
    assert calls == []


def test_pipelines_git_auto_commit(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Commit automatico: exito con push, fallo de git y excepcion."""
    pushed: list[str] = []
    monkeypatch.setattr(pipelines, "_auto_push", lambda: pushed.append("push"))
    monkeypatch.setattr(
        subprocess, "run",
        lambda cmd, **k: SimpleNamespace(returncode=0, stdout="", stderr=""),
    )
    assert pipelines._git_auto_commit("feat: x") is True
    assert pushed == ["push"] and "Commit automatico exitoso" in capsys.readouterr().out
    monkeypatch.setattr(
        subprocess, "run",
        lambda cmd, **k: SimpleNamespace(returncode=1, stdout="", stderr="error git"),
    )
    assert pipelines._git_auto_commit("feat: x") is False
    assert "Error en commit" in capsys.readouterr().out

    def boom(*args: Any, **kwargs: Any) -> Any:
        raise OSError("sin git")

    monkeypatch.setattr(subprocess, "run", boom)
    assert pipelines._git_auto_commit("feat: x") is False


def test_pipelines_auto_blocked(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Modo automatico bloquea commit si hay bugs criticos."""
    report = config.IterationReport(bugs_critical=2, commit_message_suggested="feat: x")
    monkeypatch.setattr(pipelines, "run_pipeline", lambda **kwargs: report)
    called: list[str] = []
    monkeypatch.setattr(
        pipelines, "_git_auto_commit", lambda msg: called.append(msg) or True
    )
    result = pipelines.run_auto_pipeline()
    assert result["status"] == "blocked" and result["criticals"] == 2
    assert result["commit_message"] == "feat: x" and called == []
    assert "Pipeline bloqueado" in capsys.readouterr().out


def test_pipelines_auto_sin_mensaje_y_commit(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Modo automatico omite commit sin mensaje y commitea si hay mensaje."""
    report = config.IterationReport()
    monkeypatch.setattr(pipelines, "run_pipeline", lambda **kwargs: report)
    result = pipelines.run_auto_pipeline()
    assert result["status"] == "ok" and result["auto_commit"] is False
    assert "No se genero mensaje" in capsys.readouterr().out
    report2 = config.IterationReport(commit_message_suggested="# c\nfeat: x")
    monkeypatch.setattr(pipelines, "run_pipeline", lambda **kwargs: report2)
    captured: list[str] = []
    monkeypatch.setattr(
        pipelines, "_git_auto_commit", lambda msg: captured.append(msg) or True
    )
    result2 = pipelines.run_auto_pipeline()
    assert result2["auto_commit"] is True and result2["commit_message"] == "feat: x"
    assert captured == ["feat: x"]


def test_pipelines_get_staged_files(monkeypatch: pytest.MonkeyPatch) -> None:
    """Obtiene staged limpiando lineas vacias y devuelve lista vacia ante error."""
    monkeypatch.setattr(
        subprocess, "run",
        lambda cmd, **k: SimpleNamespace(returncode=0, stdout=" a.py \nb.py\n\n", stderr=""),
    )
    assert pipelines._get_staged_files() == ["a.py", "b.py"]

    def boom(*args: Any, **kwargs: Any) -> Any:
        raise OSError("git")

    monkeypatch.setattr(subprocess, "run", boom)
    assert pipelines._get_staged_files() == []


def test_pipelines_filter_and_print_scope(capsys: pytest.CaptureFixture[str]) -> None:
    """Filtra archivos staged al scope y resume listas largas."""
    staged = [
        "harness/a.py", ".opencode/b.md", "harness/db/c.py",
        "harness/__pycache__/d.pyc", "harness/.git/e", "scripts/f.py",
    ]
    assert pipelines._filter_precommit_scope(staged) == ["harness/a.py", ".opencode/b.md"]
    many = [f"harness/f{i}.py" for i in range(12)]
    pipelines._print_precommit_scope(many)
    out = capsys.readouterr().out
    assert "Scoping 12 staged file(s) in scope" in out and "... and 2 more" in out


def test_pipelines_report_precommit_bugs_y_security(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Reporta bugs y hallazgos de seguridad con y sin incidencias."""
    assert pipelines._report_precommit_bugs([]) == (False, False)
    assert "0 issues" in capsys.readouterr().out
    crit = SimpleNamespace(severity="critical", file="a.py", line=1, message="c")
    major = SimpleNamespace(severity="major", file="b.py", line=2, message="m")
    minor = SimpleNamespace(severity="minor", file="c.py", line=3, message="n")
    assert pipelines._report_precommit_bugs([crit, major, minor]) == (True, True)
    out = capsys.readouterr().out
    assert "[CRITICAL] 1 bug" in out and "[MAJOR] 1 bug" in out
    assert "1 bug(s) minor" in out
    assert pipelines._report_precommit_security([]) == (False, False)
    capsys.readouterr()
    sec_crit = SimpleNamespace(severity="critical", file="s.py", line=4, message="secreto")
    sec_major = SimpleNamespace(severity="major", file="s2.py", line=5, message="major")
    sec_minor = SimpleNamespace(severity="minor", file="s3.py", line=6, message="minor")
    assert pipelines._report_precommit_security([sec_crit, sec_major, sec_minor]) == (True, True)
    out_sec = capsys.readouterr().out
    assert "secreto(s) encontrado(s)" in out_sec and "[SECRET]" in out_sec


def test_pipelines_precommit_security_phase(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Fase de seguridad pre-commit respeta skip y reporta criticos."""
    assert pipelines._report_precommit_security_phase(True, ["harness/a.py"]) == (False, False)
    assert "SKIP" in capsys.readouterr().out
    sec = SimpleNamespace(severity="critical", file="a.py", line=1, message="secreto")
    monkeypatch.setattr(pipelines, "security_scan", lambda directory, changed_files: [sec])
    assert pipelines._report_precommit_security_phase(False, ["harness/a.py"]) == (True, False)


def test_pipelines_precommit_exit_code(capsys: pytest.CaptureFixture[str]) -> None:
    """Veredicto pre-commit: 1 con criticos, 2 con warnings y 0 limpio."""
    assert pipelines._precommit_exit_code(True, False, False) == 1
    assert "ABORT" in capsys.readouterr().out
    assert pipelines._precommit_exit_code(False, True, False) == 1
    capsys.readouterr()
    assert pipelines._precommit_exit_code(False, False, True) == 2
    assert "WARN" in capsys.readouterr().out
    assert pipelines._precommit_exit_code(False, False, False) == 0
    assert "All checks passed" in capsys.readouterr().out


def test_pipelines_precommit_sin_archivos(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Pre-commit retorna 0 si no hay staged o ninguno en scope."""
    monkeypatch.setattr(pipelines, "_get_staged_files", list)
    assert pipelines._run_pre_commit_pipeline() == 0
    assert "No staged files" in capsys.readouterr().out
    monkeypatch.setattr(pipelines, "_get_staged_files", lambda: ["docs/a.md"])
    assert pipelines._run_pre_commit_pipeline() == 0
    assert "No relevant files in scope" in capsys.readouterr().out


def test_pipelines_precommit_ok_y_skip_security(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Pre-commit limpio con skip de seguridad retorna 0 e imprime resumen."""
    monkeypatch.setattr(pipelines, "_get_staged_files", lambda: ["harness/a.py"])
    monkeypatch.setattr(pipelines, "scan_for_bugs", lambda directory, changed_files: [])
    monkeypatch.setattr(pipelines, "auto_fix_bugs", lambda bugs, dry_run: bugs)
    monkeypatch.setattr(
        "harness.scripts.end_of_iteration.phase4_tokens._estimate_tokens_from_git",
        lambda: config.TokenReport(tokens_input_total=10, tokens_output_total=2),
    )
    code = pipelines._run_pre_commit_pipeline(skip_security=True)
    out = capsys.readouterr().out
    assert code == 0 and "All checks passed" in out
    assert "Security scan omitido" in out and "Input: ~10 tokens" in out


def test_pipelines_precommit_bloqueado_por_critico(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Pre-commit bloquea con codigo 1 si hay bug critico o secreto."""
    monkeypatch.setattr(pipelines, "_get_staged_files", lambda: ["harness/a.py"])
    crit = SimpleNamespace(severity="critical", file="a.py", line=1, message="fallo")
    monkeypatch.setattr(pipelines, "scan_for_bugs", lambda directory, changed_files: [crit])
    monkeypatch.setattr(pipelines, "auto_fix_bugs", lambda bugs, dry_run: bugs)
    sec = SimpleNamespace(severity="major", file="a.py", line=2, message="sec")
    monkeypatch.setattr(pipelines, "security_scan", lambda directory, changed_files: [sec])
    monkeypatch.setattr(
        "harness.scripts.end_of_iteration.phase4_tokens._estimate_tokens_from_git",
        lambda: config.TokenReport(),
    )
    code = pipelines._run_pre_commit_pipeline(skip_security=False)
    out = capsys.readouterr().out
    assert code == 1 and "Commit blocked" in out and "[CRITICAL]" in out


def test_pipelines_watch_sections(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Secciones watch reportan bugs y secretos criticos resumidos."""
    crit = SimpleNamespace(severity="critical", file="a.py", line=1, message="critico")
    major = SimpleNamespace(severity="major", file="b.py", line=2, message="mayor")
    monkeypatch.setattr(pipelines, "scan_for_bugs", lambda directory, changed_files: [crit, major])
    pipelines._watch_bug_section(["harness/a.py"])
    out = capsys.readouterr().out
    assert "[Bug hunting]: 2 issues (1 critical)" in out and "MAJOR: b.py" in out
    sec = SimpleNamespace(severity="critical", file="c.py", line=3, message="secreto")
    monkeypatch.setattr(pipelines, "security_scan", lambda directory, changed_files: [sec])
    pipelines._watch_security_section(["harness/a.py"])
    out_sec = capsys.readouterr().out
    assert "[Security scan]: 1 issues (1 secrets)" in out_sec and "SECRET: c.py" in out_sec


def test_pipelines_watch_pipeline_y_vacio(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Watch retorna 0 sin archivos o ejecuta secciones y tokens si hay scope."""
    monkeypatch.setattr(pipelines, "_get_git_uncommitted", list)
    monkeypatch.setattr(pipelines, "_get_changed_files_since_last_commit", list)
    assert pipelines._run_watch_pipeline() == 0
    assert capsys.readouterr().out == ""
    changed = ["harness/a.py", "harness/db/x.py"]
    monkeypatch.setattr(pipelines, "_get_git_uncommitted", lambda: changed)
    called: list[list[str]] = []
    monkeypatch.setattr(pipelines, "_watch_bug_section", lambda files: called.append(files))
    monkeypatch.setattr(pipelines, "_watch_security_section", lambda files: called.append(files))
    monkeypatch.setattr(
        "harness.scripts.end_of_iteration.phase4_tokens._estimate_tokens_from_git",
        lambda: config.TokenReport(tokens_input_total=10, tokens_output_total=2),
    )
    assert pipelines._run_watch_pipeline() == 0
    assert called == [["harness/a.py"], ["harness/a.py"]]
    assert "[Tokens]: ~10 input / ~2 output" in capsys.readouterr().out


def test_pipelines_main_report_quick_auto(monkeypatch: pytest.MonkeyPatch) -> None:
    """Entrypoint despacha a report, quick y auto segun flags."""
    calls: list[str] = []
    monkeypatch.setattr(pipelines, "print_last_report", lambda: calls.append("report"))
    monkeypatch.setattr(pipelines, "run_quick_pipeline", lambda: calls.append("quick") or {})
    monkeypatch.setattr(pipelines, "run_auto_pipeline", lambda: calls.append("auto") or {})
    cases = [(_args(report=True), "report"), (_args(quick=True), "quick"), (_args(auto=True), "auto")]
    for namespace, expected in cases:
        monkeypatch.setattr(pipelines, "parse_args", lambda ns=namespace: ns)
        pipelines.main()
    assert calls == ["report", "quick", "auto"]


def test_pipelines_main_precommit_watch_y_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """Entrypoint despacha a pre-commit, watch y pipeline por defecto."""
    calls: list[Any] = []
    pre = _args(pre_commit=True)
    monkeypatch.setattr(pipelines, "parse_args", lambda: pre)
    monkeypatch.setattr(
        pipelines, "_run_pre_commit_pipeline",
        lambda skip_security=False: calls.append(("pre", skip_security)) or 3,
    )
    with pytest.raises(SystemExit) as exc:
        pipelines.main()
    assert exc.value.code == 3 and calls == [("pre", False)]
    watch = _args(watch=True)
    monkeypatch.setattr(pipelines, "parse_args", lambda: watch)
    monkeypatch.setattr(
        pipelines, "_run_watch_pipeline", lambda: calls.append(("watch",)) or 0
    )
    with pytest.raises(SystemExit) as exc2:
        pipelines.main()
    assert exc2.value.code == 0 and calls[-1] == ("watch",)
    default = _args(skip_bugs=True, skip_docs=True, dry_run=True)
    monkeypatch.setattr(pipelines, "parse_args", lambda: default)
    monkeypatch.setattr(
        pipelines, "run_pipeline",
        lambda **kwargs: calls.append(("default", kwargs)),
    )
    pipelines.main()
    assert calls[-1][0] == "default"
    assert calls[-1][1]["skip_bugs"] is True and calls[-1][1]["skip_security"] is False
    assert calls[-1][1]["skip_docs"] is True and calls[-1][1]["dry_run"] is True
