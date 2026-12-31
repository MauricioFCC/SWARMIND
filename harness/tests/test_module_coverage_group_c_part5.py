"""Cobertura SP-21 grupo C parte 5: ejecutor de fases del pipeline.

Ejercita ``phases.py`` con reportes y hallazgos construidos en memoria;
no ejecuta git ni escribe archivos en el repositorio.
"""
from __future__ import annotations

from typing import Any

import pytest

from harness.scripts.end_of_iteration import config, phases


def _bug(**overrides: Any) -> Any:
    """Crea un BugFinding con valores por defecto."""
    data: dict[str, Any] = {
        "file": "a.py", "line": 1, "severity": "minor", "category": "cat",
        "message": "mensaje", "snippet": "", "auto_fixable": False, "status": "open",
    }
    data.update(overrides)
    return config.BugFinding(**data)


def test_phases_print_bug_findings_y_criticos(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Imprime hallazgos de bugs y decide abortar o bloquear por criticos."""
    crit = _bug(severity="critical", message="critico")
    major = _bug(severity="major", message="mayor")
    review = _bug(status="needs_review", message="revisar")
    phases._print_bug_findings([crit, major], [crit], [major], [], [review])
    out = capsys.readouterr().out
    assert "2 bugs encontrados" in out and "[CRITICAL]" in out and "[REVIEW]" in out
    phases._handle_critical_bugs([crit], dry_run=True, auto_commit=False)
    phases._handle_critical_bugs([crit], dry_run=False, auto_commit=True)
    assert "BLOCKED" in capsys.readouterr().out
    with pytest.raises(SystemExit) as exc:
        phases._handle_critical_bugs([crit], dry_run=False, auto_commit=False)
    assert exc.value.code == 1


def test_phases_bugs_skip_y_ejecucion(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Ejecuta fase de bugs, actualiza reporte y respeta skip."""
    report = config.IterationReport()
    context: dict[str, Any] = {"report": report, "skip_bugs": True, "dry_run": True}
    assert phases._phase_bugs(context) is context
    assert "SKIP" in capsys.readouterr().out
    crit = _bug(severity="critical", status="open")
    major = _bug(severity="major", status="open")
    monkeypatch.setattr(phases, "scan_for_bugs", lambda **kwargs: [crit, major])
    fixed = [_bug(severity="critical", status="fixed"), major]
    monkeypatch.setattr(phases, "auto_fix_bugs", lambda bugs, dry_run: fixed)
    context = {
        "report": report, "skip_bugs": False, "dry_run": True,
        "changed_files": ["a.py"], "auto_commit": False,
    }
    result = phases._phase_bugs(context)
    assert report.bugs_found == 2 and report.bugs_critical == 1
    assert report.bugs_fixed == 1 and report.bugs_needs_review == 0
    assert result["bugs"] is fixed and result["sec_findings"] == []


def test_phases_security_y_docs_skip(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Respeta skip en fases de seguridad y docs."""
    report = config.IterationReport()
    skip_ctx = {"report": report, "skip_security": True, "skip_docs": True}
    assert phases._phase_security(skip_ctx) is skip_ctx
    assert phases._phase_docs(skip_ctx) is skip_ctx
    assert capsys.readouterr().out.count("SKIP") == 2


def test_phases_security_y_docs_ejecucion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Ejecuta fases de seguridad y docs y actualiza el reporte."""
    report = config.IterationReport()
    crit = config.SecurityFinding(
        file="a.py", line=1, severity="critical", category="hardcoded_secret",
        message="secreto",
    )
    minor = config.SecurityFinding(
        file="b.py", line=2, severity="minor", category="http_url", message="http",
    )
    monkeypatch.setattr(phases, "security_scan", lambda **kwargs: [crit, minor])
    ctx: dict[str, Any] = {
        "report": report, "skip_security": False, "changed_files": ["a.py"],
    }
    phases._phase_security(ctx)
    assert report.security_issues == 2 and report.secrets_found == 1
    assert ctx["sec_findings"] == [crit, minor]
    stale = [config.DocsStaleness("m", "d", "outdated", "msg")]
    monkeypatch.setattr(
        phases, "check_and_update_docs", lambda changed, dry_run: (stale, 2)
    )
    doc_ctx: dict[str, Any] = {
        "report": report, "skip_docs": False, "dry_run": True,
        "changed_files": ["a.py"],
    }
    phases._phase_docs(doc_ctx)
    assert report.docs_updated == 2 and report.docs_stale == 1
    assert doc_ctx["docs_stale"] == stale


def test_phases_tokens(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Ejecuta fase de tokens y guarda el reporte en el contexto."""
    token_rep = config.TokenReport(
        prompts_enviados=2, tokens_input_total=100, tokens_output_total=20,
        tokens_ahorrados_por_routing=65, tokens_ahorrados_por_skills=11,
        eficiencia={"routing": "65% ahorro", "skills": "10% ahorro"},
    )
    monkeypatch.setattr(phases, "calculate_iteration_cost", lambda: token_rep)
    report = config.IterationReport()
    ctx: dict[str, Any] = {"report": report, "changed_files": ["a.py", "b.py"]}
    result = phases._phase_tokens(ctx)
    assert report.token_report is token_rep and result["token_rep"] is token_rep
    out = capsys.readouterr().out
    assert "Archivos cambiados:   2" in out and "routing: " in out


def test_phases_commit_modos(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Cubre fase de commit en modo auto, dry-run e interactivo."""
    monkeypatch.setattr(phases, "prepare_commit", lambda *args: "feat: algo\ncuerpo")
    report = config.IterationReport()
    auto_ctx: dict[str, Any] = {"report": report, "auto_commit": True, "dry_run": False}
    phases._phase_commit(auto_ctx)
    assert report.commit_message_suggested.startswith("feat: algo")
    assert "feat: algo" in capsys.readouterr().out
    dry_ctx: dict[str, Any] = {"report": report, "auto_commit": False, "dry_run": True}
    phases._phase_commit(dry_ctx)
    out = capsys.readouterr().out
    assert "DRY-RUN" in out and "cuerpo" in out
    sent: list[str] = []
    monkeypatch.setattr(phases, "interactive_commit", lambda msg: sent.append(msg))
    real_ctx: dict[str, Any] = {"report": report, "auto_commit": False, "dry_run": False}
    phases._phase_commit(real_ctx)
    assert sent == ["feat: algo\ncuerpo"]


def test_phases_recursive_y_error() -> None:
    """Ejecuta fases por recursion, retorna en caso base y maneja errores."""
    order: list[str] = []

    def first(ctx: dict[str, Any]) -> dict[str, Any]:
        order.append("a")
        ctx["a"] = True
        return ctx

    def second(ctx: dict[str, Any]) -> dict[str, Any]:
        order.append("b")
        return ctx

    ctx: dict[str, Any] = {}
    result = phases.run_pipeline_recursive([("a", first), ("b", second)], 0, ctx)
    assert order == ["a", "b"] and result is ctx and result["a"] is True
    assert phases.run_pipeline_recursive([], 0, ctx) is ctx
    expected = ["bugs", "security", "docs", "tokens", "commit"]
    assert [name for name, _ in phases.PHASES] == expected

    def fail(ctx: dict[str, Any]) -> dict[str, Any]:
        raise RuntimeError("fallo fase")

    with pytest.raises(RuntimeError):
        phases.run_pipeline_recursive([("x", fail)], 0, {"auto_commit": False})
    recovered = phases.run_pipeline_recursive(
        [("x", fail), ("y", second)], 0, {"auto_commit": True}
    )
    assert recovered.get("auto_commit") is True
