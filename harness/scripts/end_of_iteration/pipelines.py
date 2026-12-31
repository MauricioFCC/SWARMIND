"""Pipelines de ejecucion y entry point CLI de fin de iteracion.

Submodulo interno del paquete :mod:`harness.scripts.end_of_iteration`.

Extraido de forma mecanica desde ``__init__.py`` (regla AGR: archivos
< 500 lineas). Define ``run_pipeline``, ``run_quick_pipeline``,
``run_auto_pipeline``, ``_run_pre_commit_pipeline``, ``_run_watch_pipeline``
y ``main``. Los cuerpos son identicos al original; solo cambia la ubicacion
fisica del codigo.
"""

from __future__ import annotations

import sys
import time
from datetime import UTC, datetime
from typing import Any

from .cli import parse_args
from .config import (
    PROJECT_ROOT,
    IterationReport,
    _bold,
    _cyan,
    _err,
    _get_changed_files_since_last_commit,
    _get_git_uncommitted,
    _ok,
    _safe_print,
    _warn,
)
from .display import print_last_report
from .phase1_bugs import auto_fix_bugs, scan_for_bugs
from .phase2_security import security_scan
from .phases import PHASES, run_pipeline_recursive
from .reporting import _save_report_to_json, _save_report_to_lancedb

# =============================================================================
# Main Pipeline
# =============================================================================


def _print_changed_files(changed_files: list[str], dry_run: bool) -> None:
    """Imprime el modo dry-run y la lista de archivos cambiados."""
    if dry_run:
        _safe_print(f"  {_cyan('[DRY-RUN]')} Modo simulado - no se modificaran archivos")
    _safe_print(f"  Archivos cambiados: {len(changed_files)}")
    if changed_files:
        for f in changed_files[:10]:
            _safe_print(f"    {f}")
        if len(changed_files) > 10:
            _safe_print(f"    ... y {len(changed_files) - 10} mas")


def _build_pipeline_context(
    report: IterationReport,
    changed_files: list[str],
    skip_bugs: bool,
    skip_security: bool,
    skip_docs: bool,
    dry_run: bool,
    auto_commit: bool,
) -> dict[str, Any]:
    """Construye el contexto compartido entre fases del pipeline."""
    return {
        "report": report,
        "changed_files": changed_files,
        "skip_bugs": skip_bugs,
        "skip_security": skip_security,
        "skip_docs": skip_docs,
        "dry_run": dry_run,
        "auto_commit": auto_commit,
        "bugs": [],
        "sec_findings": [],
        "docs_stale": [],
        "token_rep": None,
    }


def run_pipeline(
    skip_bugs: bool = False,
    skip_security: bool = False,
    skip_docs: bool = False,
    dry_run: bool = False,
    auto_commit: bool = False,
) -> IterationReport:
    """Run the complete end-of-iteration pipeline."""
    start_time = time.time()
    report = IterationReport(timestamp=datetime.now(UTC).isoformat())
    changed_files = _get_changed_files_since_last_commit()
    if not changed_files:
        changed_files = _get_git_uncommitted()
    report.files_changed = changed_files
    _print_changed_files(changed_files, dry_run)
    context = _build_pipeline_context(
        report, changed_files, skip_bugs, skip_security, skip_docs, dry_run, auto_commit
    )
    context = run_pipeline_recursive(PHASES, 0, context)
    report.elapsed_seconds = time.time() - start_time
    _safe_print(f"\n  Pipeline completado en {report.elapsed_seconds:.2f}s")
    _save_report_to_json(report)
    _save_report_to_lancedb(report)
    return report


# =============================================================================
# Modo rapido y automatico
# =============================================================================


def _print_quick_header() -> None:
    """Imprime la cabecera del modo rapido."""
    _safe_print()
    _safe_print(f"  {_bold('Modo rapido activado')}")
    _safe_print()


def _print_quick_bugs(criticals: list[Any], majors: list[Any], minors: list[Any]) -> None:
    """Imprime el resumen de bugs del modo rapido."""
    _safe_print(f"    {len(criticals)} critical, {len(majors)} major, {len(minors)} minor")
    for b in criticals[:5]:
        _safe_print(f"    {_err('[BUG]')} {b.file}:{b.line} - {b.message}")
    for b in majors[:5]:
        _safe_print(f"    {_warn('[BUG]')} {b.file}:{b.line} - {b.message}")


def _print_quick_verdict(criticals: list[Any], elapsed: float) -> str:
    """Imprime el veredicto final del modo rapido y lo retorna."""
    if criticals:
        _safe_print(f"\n    {_err('Criticals encontrados. Revisar manualmente.')}")
        for b in criticals[:5]:
            _safe_print(f"    {_err('[CRITICAL]')} {b.file}:{b.line} - {b.message}")
        status = "blocked"
    else:
        _safe_print(f"\n    {_ok('Modo rapido completado.')}")
        status = "ok"
    _safe_print(f"    ({elapsed:.2f}s)")
    return status


def run_quick_pipeline() -> dict[str, Any]:
    """Modo rapido: solo bugs + tokens, salta security, docs y commit."""
    start_time = time.time()
    _print_quick_header()
    staged = _get_staged_files()
    if not staged:
        staged = _get_git_uncommitted()
    scope_files = [
        f for f in staged
        if not f.startswith("harness/db/") and "__pycache__" not in f and ".git/" not in f
    ]
    _safe_print(f"  {_bold('Bug Hunting...')}")
    bugs = scan_for_bugs(directory=".", changed_files=scope_files)
    bugs = auto_fix_bugs(bugs, dry_run=True)
    criticals = [b for b in bugs if b.severity == "critical"]
    majors = [b for b in bugs if b.severity == "major"]
    minors = [b for b in bugs if b.severity == "minor"]
    _print_quick_bugs(criticals, majors, minors)
    _safe_print(f"\n  {_bold('Token Report...')}")
    from .phase4_tokens import _estimate_tokens_from_git
    token_rep = _estimate_tokens_from_git()
    _safe_print(f"    Input: ~{token_rep.tokens_input_total:,} tokens")
    _safe_print(f"    Output: ~{token_rep.tokens_output_total:,} tokens")
    elapsed = time.time() - start_time
    status = _print_quick_verdict(criticals, elapsed)
    return {"status": status, "criticals": len(criticals), "bugs": len(bugs), "elapsed": elapsed}


def _clean_commit_message(commit_msg: str) -> str:
    """Limpia comentarios y lineas vacias del mensaje de commit."""
    clean_lines = [line for line in commit_msg.split('\n') if not line.strip().startswith('#')]
    clean_msg = '\n'.join(line for line in clean_lines if line.strip())
    if not clean_msg:
        clean_msg = "chore: actualizacion automatica"
    return clean_msg


def _auto_push() -> None:
    """Pregunta al usuario y ejecuta git push si confirma."""
    import subprocess
    _safe_print()
    try:
        push = input(f"  {_bold('Hacer push automatico?')} [y/N]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        push = ""
    if push == "y":
        r2 = subprocess.run(
            ["git", "push"], capture_output=True, text=True, timeout=60,
            cwd=str(PROJECT_ROOT), check=False,
        )
        if r2.returncode == 0:
            _safe_print(f"    {_ok('Push exitoso')}")
        else:
            _safe_print(f"    {_warn(f'Push fallo: {r2.stderr[:200]}')}")


def _git_auto_commit(clean_msg: str) -> bool:
    """Ejecuta git commit y pregunta por push; devuelve si commiteo."""
    import subprocess
    try:
        r = subprocess.run(
            ["git", "commit", "-m", clean_msg],
            capture_output=True, text=True, timeout=30, cwd=str(PROJECT_ROOT), check=False,
        )
        if r.returncode == 0:
            _safe_print(f"    {_ok('Commit automatico exitoso')}")
            _auto_push()
            return True
        _safe_print(f"    {_warn(f'Error en commit: {r.stderr[:200]}')}")
        return False
    except Exception as exc:  # noqa: BLE001
        _safe_print(f"    {_warn(f'Error en commit: {exc}')}")
        return False


def run_auto_pipeline() -> dict[str, Any]:
    """Modo automatico: ejecuta pipeline completo, hace commit si no hay criticals."""
    _safe_print()
    _safe_print(f"  {_bold('Modo automatico activado')}")
    _safe_print()
    report = run_pipeline(auto_commit=True)
    if report.bugs_critical > 0:
        _safe_print(f"\n    {_err('Pipeline bloqueado por issues criticos. No se hara commit.')}")
        return {
            "status": "blocked",
            "criticals": report.bugs_critical,
            "report": report,
            "commit_message": report.commit_message_suggested,
        }
    _safe_print(f"\n  {_bold('Preparando commit automatico...')}")
    commit_msg = report.commit_message_suggested
    if not commit_msg or not commit_msg.strip():
        _safe_print(f"    {_warn('No se genero mensaje de commit. Omitiendo.')}")
        return {"status": "ok", "auto_commit": False, "report": report}
    clean_msg = _clean_commit_message(commit_msg)
    auto_committed = _git_auto_commit(clean_msg)
    return {
        "status": "ok",
        "auto_commit": auto_committed,
        "commit_message": clean_msg,
        "report": report,
    }


# =============================================================================
# Pre-commit & Watch pipelines
# =============================================================================


def _get_staged_files() -> list[str]:
    """Obtiene la lista de archivos staged en el indice de git."""
    import subprocess as _subprocess
    try:
        result = _subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            capture_output=True, text=True, timeout=15, cwd=str(PROJECT_ROOT), check=False,
        )
        return [f.strip() for f in result.stdout.split("\n") if f.strip()]
    except Exception:  # noqa: BLE001
        return []


def _filter_precommit_scope(staged: list[str]) -> list[str]:
    """Filtra archivos staged relevantes dentro de harness/ y .opencode/."""
    scope_files = [f for f in staged if f.startswith(("harness/", ".opencode/"))]
    return [
        f for f in scope_files
        if not f.startswith("harness/db/") and "__pycache__" not in f and ".git/" not in f
    ]


def _print_precommit_scope(scope_files: list[str]) -> None:
    """Imprime el resumen de archivos staged dentro de scope."""
    _safe_print(f"  Scoping {len(scope_files)} staged file(s) in scope...")
    for f in scope_files[:10]:
        _safe_print(f"    {f}")
    if len(scope_files) > 10:
        _safe_print(f"    ... and {len(scope_files) - 10} more")


def _report_precommit_bugs(bugs: list[Any]) -> tuple[bool, bool]:
    """Reporta bugs encontrados; retorna (hay_criticos, hay_warnings)."""
    critical_bugs = [b for b in bugs if b.severity == "critical"]
    major_bugs = [b for b in bugs if b.severity == "major"]
    minor_bugs = [b for b in bugs if b.severity == "minor"]
    if critical_bugs:
        _safe_print(f"    {_err(f'[CRITICAL] {len(critical_bugs)} bug(s) critico(s)')}")
        for b in critical_bugs[:5]:
            _safe_print(f"    {_err('[BUG]')} {b.file}:{b.line} - {b.message}")
    has_warnings = False
    if major_bugs:
        _safe_print(f"    {_warn(f'[MAJOR] {len(major_bugs)} bug(s) major')}")
        has_warnings = True
    if minor_bugs:
        _safe_print(f"    {len(minor_bugs)} bug(s) minor")
        has_warnings = True
    if not critical_bugs and not major_bugs and not minor_bugs:
        _safe_print(f"    {_ok('0 issues')}")
    return bool(critical_bugs), has_warnings


def _report_precommit_security(sec_findings: list[Any]) -> tuple[bool, bool]:
    """Reporta hallazgos de seguridad; retorna (hay_criticos, hay_warnings)."""
    critical_sec = [s for s in sec_findings if s.severity == "critical"]
    major_sec = [s for s in sec_findings if s.severity == "major"]
    minor_sec = [s for s in sec_findings if s.severity == "minor"]
    if critical_sec:
        _safe_print(f"    {_err(f'[CRITICAL] {len(critical_sec)} secreto(s) encontrado(s)')}")
        for s in critical_sec[:5]:
            _safe_print(f"    {_err('[SECRET]')} {s.file}:{s.line} - {s.message}")
    has_warnings = False
    if major_sec:
        _safe_print(f"    {_warn(f'[MAJOR] {len(major_sec)} issue(s) de seguridad')}")
        has_warnings = True
    if minor_sec:
        _safe_print(f"    {len(minor_sec)} issue(s) de seguridad menores")
        has_warnings = True
    if not critical_sec and not major_sec and not minor_sec:
        _safe_print(f"    {_ok('0 issues')}")
    return bool(critical_sec), has_warnings


def _report_precommit_security_phase(
    skip_security: bool,
    scope_files: list[str],
) -> tuple[bool, bool]:
    """Ejecuta y reporta el scan de seguridad del pre-commit."""
    _safe_print(f"  {_bold('[Security scan]')}...")
    if skip_security:
        _safe_print(f"    {_warn('[SKIP]')} Security scan omitido (modo rapido).")
        return False, False
    sec_findings = security_scan(directory=".", changed_files=scope_files)
    return _report_precommit_security(sec_findings)


def _precommit_exit_code(
    critical_bugs: bool,
    sec_critical_found: bool,
    has_warnings: bool,
) -> int:
    """Imprime el veredicto final y retorna el codigo de salida."""
    if critical_bugs or sec_critical_found:
        _safe_print(f"\n  {_err('[ABORT]')} Critical issues found. Commit blocked.")
        _safe_print("  Fix issues or use `git commit --no-verify` to skip.")
        return 1
    if has_warnings:
        _safe_print(f"\n  {_warn('[WARN]')} Minor issues found. Commit allowed with --no-verify.")
        return 2
    _safe_print(f"\n  {_ok('[OK]')} All checks passed.")
    return 0


def _run_pre_commit_pipeline(skip_security: bool = False) -> int:
    """Pipeline rapido, silencioso y no interactivo para hooks pre-commit."""
    start = time.time()
    staged = _get_staged_files()
    if not staged:
        _safe_print("    No staged files to check.")
        return 0
    scope_files = _filter_precommit_scope(staged)
    if not scope_files:
        _safe_print("    No relevant files in scope (harness/ or .opencode/).")
        return 0
    _print_precommit_scope(scope_files)
    _safe_print(f"  {_bold('[Bug hunting]')}...")
    bugs = scan_for_bugs(directory=".", changed_files=scope_files)
    bugs = auto_fix_bugs(bugs, dry_run=True)
    critical_bugs, has_warnings = _report_precommit_bugs(bugs)
    sec_critical, sec_warnings = _report_precommit_security_phase(
        skip_security, scope_files
    )
    has_warnings = has_warnings or sec_warnings
    _safe_print(f"  {_bold('[Token report]')}...")
    from .phase4_tokens import _estimate_tokens_from_git
    token_rep = _estimate_tokens_from_git()
    _safe_print(
        f"    Input: ~{token_rep.tokens_input_total:,} tokens / "
        f"Output: ~{token_rep.tokens_output_total:,} tokens"
    )
    elapsed = time.time() - start
    _safe_print(f"  Completed in {elapsed:.2f}s")
    return _precommit_exit_code(critical_bugs, sec_critical, has_warnings)


def _watch_bug_section(scope_files: list[str]) -> None:
    """Ejecuta y reporta la seccion de bugs del modo watch."""
    bugs = scan_for_bugs(directory=".", changed_files=scope_files)
    critical_bugs = [b for b in bugs if b.severity == "critical"]
    major_bugs = [b for b in bugs if b.severity == "major"]
    bug_summary = f"{len(bugs)} issues"
    if critical_bugs:
        bug_summary += f" ({len(critical_bugs)} critical)"
    _safe_print(f"  [Bug hunting]: {bug_summary}")
    for b in critical_bugs[:3]:
        _safe_print(f"    CRITICAL: {b.file}:{b.line} - {b.message[:80]}")
    for b in major_bugs[:3]:
        _safe_print(f"    MAJOR: {b.file}:{b.line} - {b.message[:80]}")


def _watch_security_section(scope_files: list[str]) -> None:
    """Ejecuta y reporta la seccion de seguridad del modo watch."""
    sec_findings = security_scan(directory=".", changed_files=scope_files)
    critical_sec = [s for s in sec_findings if s.severity == "critical"]
    sec_summary = f"{len(sec_findings)} issues"
    if critical_sec:
        sec_summary += f" ({len(critical_sec)} secrets)"
    _safe_print(f"  [Security scan]: {sec_summary}")
    for s in critical_sec[:3]:
        _safe_print(f"    SECRET: {s.file}:{s.line} - {s.message[:80]}")


def _run_watch_pipeline() -> int:
    """Quick pipeline for --watch mode. Only phases 1, 2, 4."""
    start = time.time()
    changed_files = _get_git_uncommitted()
    if not changed_files:
        changed_files = _get_changed_files_since_last_commit()
    scope_files = [f for f in changed_files if f.startswith(("harness/", ".opencode/"))]
    scope_files = [
        f for f in scope_files
        if not f.startswith("harness/db/") and "__pycache__" not in f and ".git/" not in f
    ]
    if not scope_files:
        return 0
    _watch_bug_section(scope_files)
    _watch_security_section(scope_files)
    from .phase4_tokens import _estimate_tokens_from_git
    token_rep = _estimate_tokens_from_git()
    _safe_print(f"  [Tokens]: ~{token_rep.tokens_input_total:,} input / ~{token_rep.tokens_output_total:,} output")
    elapsed = time.time() - start
    _safe_print(f"  Done in {elapsed:.2f}s")
    return 0


# =============================================================================
# CLI entry point
# =============================================================================


def main() -> None:
    """CLI entry point for the end-of-iteration pipeline."""
    args = parse_args()

    if args.report:
        print_last_report()
        return
    if args.quick:
        run_quick_pipeline()
        return
    if args.auto:
        run_auto_pipeline()
        return
    if args.pre_commit:
        sys.exit(_run_pre_commit_pipeline(skip_security=args.quick))
    if args.watch:
        sys.exit(_run_watch_pipeline())

    run_pipeline(
        skip_bugs=args.skip_bugs,
        skip_security=args.skip_security,
        skip_docs=args.skip_docs,
        dry_run=args.dry_run,
    )
