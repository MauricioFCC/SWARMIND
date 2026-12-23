"""Cobertura SP-21 grupo C parte 3: fases 4 y 5 del pipeline.

Ejercita tokens y commit con mocks; no ejecuta git real ni modifica
archivos del repositorio.
"""
from __future__ import annotations

import builtins
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from harness.scripts.end_of_iteration import phase4_tokens, phase5_commit


def _bug(**overrides: Any) -> Any:
    """Crea un BugFinding con valores por defecto."""
    data: dict[str, Any] = {
        "file": "a.py", "line": 1, "severity": "minor", "category": "cat",
        "message": "mensaje", "snippet": "", "auto_fixable": False, "status": "open",
    }
    data.update(overrides)
    return phase5_commit.BugFinding(**data)


def test_phase4_count_tokens_y_parse_diff(tmp_path: Path) -> None:
    """Cuenta tokens aproximados, tolera archivos ausentes y parsea shortstat."""
    path = tmp_path / "texto.txt"
    path.write_text("a" * 100, encoding="utf-8")
    assert phase4_tokens._count_tokens_in_file(str(path)) == 25
    assert phase4_tokens._count_tokens_in_file(str(tmp_path / "missing.txt")) == 0
    text = " 2 files changed, 10 insertions(+), 3 deletions(-)\n"
    assert phase4_tokens._parse_diff_totals(text) == (10, 3)
    assert phase4_tokens._parse_diff_totals("") == (0, 0)
    assert phase4_tokens._parse_diff_totals("2 files changed") == (0, 0)


def test_phase4_git_shortstat_y_eficiencia(monkeypatch: pytest.MonkeyPatch) -> None:
    """Obtiene shortstat simulado y calcula porcentajes de ahorro."""
    fake = SimpleNamespace(
        stdout=" 2 files changed, 10 insertions(+), 3 deletions(-)\n", returncode=0
    )
    monkeypatch.setattr(phase4_tokens.subprocess, "run", lambda *a, **k: fake)
    assert phase4_tokens._git_shortstat().startswith("2 files changed")
    report = phase4_tokens.TokenReport(
        tokens_input_total=1000, tokens_output_total=500,
        tokens_ahorrados_por_routing=500, tokens_ahorrados_por_skills=250,
    )
    metrics = phase4_tokens._efficiency_metrics(report)
    assert metrics["routing"].startswith("33%")
    assert metrics["skills"].startswith("33%")
    assert metrics["total"].startswith("33%")
    zero = phase4_tokens._efficiency_metrics(phase4_tokens.TokenReport())
    assert all(value.startswith("0%") for value in zero.values())


def test_phase4_estimate_tokens_from_git(monkeypatch: pytest.MonkeyPatch) -> None:
    """Estima tokens desde git simulado y cae a ceros ante error."""
    monkeypatch.setattr(phase4_tokens, "_get_git_uncommitted", lambda: ["a.py", "b.py"])
    monkeypatch.setattr(
        phase4_tokens, "_git_shortstat",
        lambda: "1 file changed, 10 insertions(+), 5 deletions(-)",
    )
    monkeypatch.setattr(
        phase4_tokens.subprocess, "run",
        lambda *a, **k: SimpleNamespace(returncode=0, stdout="", stderr=""),
    )
    report = phase4_tokens._estimate_tokens_from_git()
    assert report.prompts_enviados == 2
    assert report.tokens_input_total == 450
    assert report.tokens_output_total == 90
    assert report.tokens_ahorrados_por_routing == 292
    assert report.tokens_ahorrados_por_skills == 52
    assert report.costo_estimado_usd == pytest.approx(0.0) and report.eficiencia

    def boom() -> list[str]:
        raise RuntimeError("git roto")

    monkeypatch.setattr(phase4_tokens, "_get_git_uncommitted", boom)
    failed = phase4_tokens._estimate_tokens_from_git()
    assert failed.prompts_enviados == 1 and failed.tokens_input_total == 0


def test_phase4_calculate_iteration_cost(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Devuelve el reporte dado, estima si falta y avisa si excede umbrales."""
    monkeypatch.setattr(
        phase4_tokens, "_load_config",
        lambda: {"tokens": {"warn_threshold_input": 10, "warn_threshold_output": 5}},
    )
    report = phase4_tokens.TokenReport(tokens_input_total=100, tokens_output_total=50)
    result = phase4_tokens.calculate_iteration_cost(report)
    assert result is report
    out = capsys.readouterr().out
    assert "Input tokens" in out and "Output tokens" in out
    assert out.count("excede umbral") == 2
    monkeypatch.setattr(phase4_tokens, "_estimate_tokens_from_git", lambda: report)
    assert phase4_tokens.calculate_iteration_cost() is report


def test_phase5_classify_changes(monkeypatch: pytest.MonkeyPatch) -> None:
    """Clasifica archivos git simulados en categorias conventional commit."""
    changed = [
        "harness/tests/test_x.py", "docs/guia.md",
        "harness/scripts/security/hardening.py", "harness/scripts/foo_v2.py",
        "harness/scripts/nuevo.py", "harness/orchestrator/nodo.py",
        ".opencode/agents/a.txt", "otro.txt",
    ]
    monkeypatch.setattr(phase5_commit, "_get_git_uncommitted", lambda: changed)
    cats = phase5_commit._classify_changes()
    assert cats["test"] == ["harness/tests/test_x.py"]
    assert cats["docs"] == ["docs/guia.md"]
    assert cats["security"] == ["harness/scripts/security/hardening.py"]
    assert cats["refactor"] == ["harness/scripts/foo_v2.py", "harness/orchestrator/nodo.py"]
    assert cats["feat"] == ["harness/scripts/nuevo.py"]
    assert cats["chore"] == [".opencode/agents/a.txt", "otro.txt"]


def test_phase5_tipo_y_descripcion() -> None:
    """Elige tipo conventional y arma descripcion segun categorias."""
    assert phase5_commit._commit_type({"feat": ["a"], "fix": ["b"]}) == "feat"
    assert phase5_commit._commit_type({"fix": ["b"]}) == "fix"
    assert phase5_commit._commit_type({"docs": ["a.md"]}) == "docs"
    assert phase5_commit._commit_type({"security": ["a"]}) == "security"
    assert phase5_commit._commit_type({"refactor": ["a"]}) == "refactor"
    assert phase5_commit._commit_type({}) == "chore"
    full = {"feat": ["a"], "fix": ["b"], "docs": ["c.md"], "security": ["d"]}
    parts = phase5_commit._short_desc_parts(full)
    assert parts == [
        "implementar 1 cambio(s)", "corregir 1 issue(s)",
        "actualizar documentacion", "corregir vulnerabilidades",
    ]
    assert phase5_commit._short_desc_parts({}) == ["varios cambios"]


def test_phase5_resumenes_de_cambios_bugs_seguridad_tokens() -> None:
    """Agrega resumenes de categorias, bugs, seguridad y tokens al mensaje."""
    cats = {"feat": [f"f{i}.py" for i in range(7)], "docs": ["a.md"]}
    lines: list[str] = []
    phase5_commit._append_change_summary(lines, cats)
    assert any("feat: f0.py" in line for line in lines)
    assert any("... y 2 archivo(s) mas" in line for line in lines)
    bugs = [
        _bug(severity="critical", category="c", status="fixed"),
        _bug(file="b.py", line=2, severity="major", category="m", status="needs_review"),
    ]
    phase5_commit._append_bug_summary(lines, bugs)
    sec = [phase5_commit.SecurityFinding(
        file="s.py", line=3, severity="critical", category="hardcoded_secret",
        message="secreto",
    )]
    phase5_commit._append_security_summary(lines, sec)
    token_rep = phase5_commit.TokenReport(
        tokens_input_total=100, tokens_output_total=50, eficiencia={"routing": "65%"}
    )
    phase5_commit._append_token_summary(lines, token_rep)
    text = "\n".join(lines)
    assert "CRITICAL: c en a.py:1" in text and "MAJOR: m en b.py:2" in text
    assert "SECRET: secreto en s.py:3" in text and "routing: 65%" in text


def test_phase5_prepare_commit(monkeypatch: pytest.MonkeyPatch) -> None:
    """Genera mensaje de commit con encabezado, resumenes y separadores."""
    cats = {
        "feat": ["harness/scripts/a.py"], "fix": ["b.py"], "docs": [],
        "refactor": [], "security": [], "chore": [], "test": [], "style": [],
    }
    monkeypatch.setattr(phase5_commit, "_classify_changes", lambda: cats)
    msg = phase5_commit.prepare_commit([], [], phase5_commit.TokenReport(), [])
    assert msg.splitlines()[0] == ""
    assert "feat: implementar 1 cambio(s), corregir 1 issue(s)" in msg
    assert "End of Iteration" in msg and "# Docs: 0" in msg
    monkeypatch.setattr(phase5_commit, "_supports_unicode", lambda: False)
    ascii_msg = phase5_commit.prepare_commit([], [], phase5_commit.TokenReport(), [])
    assert "-" * 67 in ascii_msg and "\u2500" not in ascii_msg


def test_phase5_checks_staging_y_diff(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Bloquea .env en staging y secretos en el diff; permite cambios limpios."""
    secret = "sk-" + "c" * 24

    def fake_run(cmd: list[str], **kwargs: Any) -> SimpleNamespace:
        if "--cached" in cmd and "--name-only" in cmd:
            return SimpleNamespace(returncode=0, stdout=".env\napp.py\n", stderr="")
        if "--cached" in cmd:
            return SimpleNamespace(returncode=0, stdout=secret, stderr="")
        return SimpleNamespace(returncode=1, stdout="", stderr="err")

    monkeypatch.setattr(phase5_commit.subprocess, "run", fake_run)
    assert phase5_commit._check_env_not_staged() is False
    assert phase5_commit._check_secrets_in_diff() is False
    out = capsys.readouterr().out
    assert "BLOCKED" in out and "SECRET" in out

    def clean_run(cmd: list[str], **kwargs: Any) -> SimpleNamespace:
        return SimpleNamespace(returncode=0, stdout="app.py\n", stderr="")

    monkeypatch.setattr(phase5_commit.subprocess, "run", clean_run)
    assert phase5_commit._check_env_not_staged() is True
    assert phase5_commit._check_secrets_in_diff() is True


def test_phase5_checks_error_y_rc_no_cero(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ante error o codigo no cero de git los chequeos preventivos permiten."""
    monkeypatch.setattr(
        phase5_commit.subprocess, "run",
        lambda *a, **k: SimpleNamespace(returncode=1, stdout="", stderr="err"),
    )
    assert phase5_commit._check_env_not_staged() is True
    assert phase5_commit._check_secrets_in_diff() is True

    def boom(*args: Any, **kwargs: Any) -> Any:
        raise OSError("git")

    monkeypatch.setattr(phase5_commit.subprocess, "run", boom)
    assert phase5_commit._check_env_not_staged() is True
    assert phase5_commit._check_secrets_in_diff() is True


def test_phase5_do_git_commit_exito(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Ejecuta commit y push simulados con exito y limpia el temporal."""
    monkeypatch.setattr(phase5_commit, "HARNESS_ROOT", tmp_path)
    monkeypatch.setattr(phase5_commit, "PROJECT_ROOT", tmp_path)

    def run_ok(cmd: list[str], **kwargs: Any) -> SimpleNamespace:
        return SimpleNamespace(returncode=0, stdout="commit hecho", stderr="")

    monkeypatch.setattr(phase5_commit.subprocess, "run", run_ok)
    assert phase5_commit._do_git_commit("feat: x") is True
    assert not (tmp_path / ".commit_msg.tmp").exists()
    out = capsys.readouterr().out
    assert "Commit exitoso" in out and "Push exitoso" in out


def test_phase5_do_git_commit_fallos_y_excepcion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Reporta fallo de commit, fallo de push y excepcion de subprocess."""
    monkeypatch.setattr(phase5_commit, "HARNESS_ROOT", tmp_path)
    monkeypatch.setattr(phase5_commit, "PROJECT_ROOT", tmp_path)

    def fail_commit(cmd: list[str], **kwargs: Any) -> SimpleNamespace:
        return SimpleNamespace(returncode=1, stdout="", stderr="sin cambios")

    monkeypatch.setattr(phase5_commit.subprocess, "run", fail_commit)
    assert phase5_commit._do_git_commit("feat: x") is False
    assert "Commit fallo" in capsys.readouterr().out

    def fail_push(cmd: list[str], **kwargs: Any) -> SimpleNamespace:
        if cmd[:2] == ["git", "commit"]:
            return SimpleNamespace(returncode=0, stdout="ok", stderr="")
        return SimpleNamespace(returncode=1, stdout="", stderr="rechazado")

    monkeypatch.setattr(phase5_commit.subprocess, "run", fail_push)
    assert phase5_commit._do_git_commit("feat: x") is True
    assert "Push fallo" in capsys.readouterr().out

    def boom(*args: Any, **kwargs: Any) -> Any:
        raise OSError("sin git")

    monkeypatch.setattr(phase5_commit.subprocess, "run", boom)
    assert phase5_commit._do_git_commit("feat: x") is False
    assert "Error en commit/push" in capsys.readouterr().out


def test_phase5_edit_commit_message_aplica(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Abre editor simulado y aplica el mensaje editado."""
    monkeypatch.setattr(phase5_commit, "HARNESS_ROOT", tmp_path)
    monkeypatch.setattr(phase5_commit, "PROJECT_ROOT", tmp_path)
    monkeypatch.setenv("EDITOR", "fake-editor")
    applied: list[str] = []
    monkeypatch.setattr(
        phase5_commit, "_do_git_commit", lambda msg: applied.append(msg) or True
    )

    def edit_run(cmd: list[str], **kwargs: Any) -> SimpleNamespace:
        Path(cmd[1]).write_text("feat: editado\n", encoding="utf-8")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(phase5_commit.subprocess, "run", edit_run)
    phase5_commit._edit_commit_message("feat: original")
    assert applied == ["feat: editado\n"]
    assert not (tmp_path / ".commit_msg_edit.tmp").exists()


def test_phase5_edit_commit_message_vacio_y_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Cancela commit si el mensaje queda vacio y captura errores de edicion."""
    monkeypatch.setattr(phase5_commit, "HARNESS_ROOT", tmp_path)
    monkeypatch.setattr(phase5_commit, "PROJECT_ROOT", tmp_path)
    monkeypatch.setenv("EDITOR", "fake-editor")
    applied: list[str] = []
    monkeypatch.setattr(
        phase5_commit, "_do_git_commit", lambda msg: applied.append(msg) or True
    )

    def empty_run(cmd: list[str], **kwargs: Any) -> SimpleNamespace:
        Path(cmd[1]).write_text("   \n", encoding="utf-8")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(phase5_commit.subprocess, "run", empty_run)
    phase5_commit._edit_commit_message("feat: original")
    assert applied == [] and "SKIP" in capsys.readouterr().out

    def boom(*args: Any, **kwargs: Any) -> Any:
        raise OSError("editor caido")

    monkeypatch.setattr(phase5_commit.subprocess, "run", boom)
    phase5_commit._edit_commit_message("feat: original")
    assert "Error al editar" in capsys.readouterr().out
    assert not (tmp_path / ".commit_msg_edit.tmp").exists()


def test_phase5_interactive_commit_abortos_y_exito(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Interactivo: aborta por .env/secretos y confirma commit con 'y'."""
    monkeypatch.setattr(phase5_commit, "_print_banner", lambda title, icon: None)
    monkeypatch.setattr(phase5_commit, "_check_env_not_staged", lambda: False)
    phase5_commit.interactive_commit("feat: x")
    assert "ABORT" in capsys.readouterr().out
    monkeypatch.setattr(phase5_commit, "_check_env_not_staged", lambda: True)
    monkeypatch.setattr(phase5_commit, "_check_secrets_in_diff", lambda: False)
    phase5_commit.interactive_commit("feat: x")
    assert "ABORT" in capsys.readouterr().out
    monkeypatch.setattr(phase5_commit, "_check_secrets_in_diff", lambda: True)
    done: list[str] = []
    monkeypatch.setattr(
        phase5_commit, "_do_git_commit", lambda msg: done.append(msg) or True
    )
    monkeypatch.setattr(builtins, "input", lambda prompt: "y")
    phase5_commit.interactive_commit("feat: x")
    assert done == ["feat: x"] and "COMMIT" in capsys.readouterr().out


def test_phase5_interactive_commit_cancelaciones(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Interactivo: edita con --edit, cancela con 'n' y tolera invalida/EOF."""
    monkeypatch.setattr(phase5_commit, "_print_banner", lambda title, icon: None)
    monkeypatch.setattr(phase5_commit, "_check_env_not_staged", lambda: True)
    monkeypatch.setattr(phase5_commit, "_check_secrets_in_diff", lambda: True)
    edited: list[str] = []
    monkeypatch.setattr(
        phase5_commit, "_edit_commit_message", lambda msg: edited.append(msg)
    )
    monkeypatch.setattr(builtins, "input", lambda prompt: "--edit")
    phase5_commit.interactive_commit("feat: x")
    assert edited == ["feat: x"]
    monkeypatch.setattr(builtins, "input", lambda prompt: "n")
    phase5_commit.interactive_commit("feat: x")
    assert "cancelado por el usuario" in capsys.readouterr().out

    calls = {"n": 0}

    def invalid_then_eof(prompt: str) -> str:
        calls["n"] += 1
        if calls["n"] == 1:
            return "quizas"
        raise EOFError

    monkeypatch.setattr(builtins, "input", invalid_then_eof)
    phase5_commit.interactive_commit("feat: x")
    assert "Opcion invalida" in capsys.readouterr().out
