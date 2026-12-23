"""
Phase 5: Commit Preparation — classify changes, suggest message, interactive commit.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

from .config import (
    HARNESS_ROOT,
    PROJECT_ROOT,
    BugFinding,
    DocsStaleness,
    SecurityFinding,
    TokenReport,
    _bold,
    _cyan,
    _err,
    _get_git_uncommitted,
    _ok,
    _print_banner,
    _safe_print,
    _supports_unicode,
    _warn,
)


def _classify_changes() -> dict[str, list[str]]:
    """Classify git changes into conventional commit categories."""
    categories: dict[str, list[str]] = {
        "feat": [], "fix": [], "docs": [], "refactor": [],
        "security": [], "chore": [], "test": [], "style": [],
    }
    changed = _get_git_uncommitted()
    for filepath in changed:
        rel = filepath.replace(os.sep, "/")
        if "test_" in rel or "/tests/" in rel:
            categories["test"].append(rel)
        elif rel.endswith(".md"):
            categories["docs"].append(rel)
        elif "security" in rel or "vuln" in rel or "cve" in rel:
            categories["security"].append(rel)
        elif "refactor" in rel or "_v2" in rel:
            categories["refactor"].append(rel)
        elif rel.startswith(("harness/scripts/", "harness/run")):
            categories["feat"].append(rel)
        elif rel.startswith("harness/orchestrator/"):
            categories["refactor"].append(rel)
        elif rel.startswith(".opencode/"):
            categories["chore"].append(rel)
        else:
            categories["chore"].append(rel)
    return categories


def _commit_type(categories: dict[str, list[str]]) -> str:
    """Determina el tipo conventional commit segun las categorias."""
    feat_count = len(categories.get("feat", []))
    fix_count = len(categories.get("fix", []))
    if feat_count > 0 and fix_count > 0:
        return "feat"
    if fix_count > 0:
        return "fix"
    if categories.get("docs"):
        return "docs"
    if categories.get("security"):
        return "security"
    if categories.get("refactor"):
        return "refactor"
    return "chore"


def _short_desc_parts(categories: dict[str, list[str]]) -> list[str]:
    """Construye las partes descriptivas del asunto del commit."""
    feat_count = len(categories.get("feat", []))
    fix_count = len(categories.get("fix", []))
    parts: list[str] = []
    if feat_count:
        parts.append(f"implementar {feat_count} cambio(s)")
    if fix_count:
        parts.append(f"corregir {fix_count} issue(s)")
    if categories.get("docs"):
        parts.append("actualizar documentacion")
    if categories.get("security"):
        parts.append("corregir vulnerabilidades")
    if not parts:
        parts.append("varios cambios")
    return parts


def _append_change_summary(
    lines: list[str], categories: dict[str, list[str]]
) -> None:
    """Agrega el resumen de cambios agrupados por categoria."""
    lines.append("# Resumen de cambios:")
    for cat, files in categories.items():
        if files:
            lines.append(f"#   {cat}: {', '.join(files[:5])}")
            if len(files) > 5:
                lines.append(f"#     ... y {len(files) - 5} archivo(s) mas")


def _append_bug_summary(lines: list[str], bugs: list[BugFinding]) -> None:
    """Agrega el resumen de bugs y sus criticos/majores al mensaje."""
    critical_bugs = [b for b in bugs if b.severity == "critical"]
    major_bugs = [b for b in bugs if b.severity == "major"]
    fixed_bugs = [b for b in bugs if b.status == "fixed"]
    review_bugs = [b for b in bugs if b.status == "needs_review"]
    lines.append("")
    lines.append(f"# Bug Hunting: {len(bugs)} encontrados, {len(fixed_bugs)} fixed, {len(review_bugs)} needs review")
    if critical_bugs:
        for b in critical_bugs[:3]:
            lines.append(f"#   CRITICAL: {b.category} en {b.file}:{b.line}")
    if major_bugs:
        for b in major_bugs[:3]:
            lines.append(f"#   MAJOR: {b.category} en {b.file}:{b.line}")


def _append_security_summary(
    lines: list[str], security: list[SecurityFinding]
) -> None:
    """Agrega el resumen de hallazgos de seguridad al mensaje."""
    critical_sec = [s for s in security if s.severity == "critical"]
    lines.append("")
    lines.append(f"# Security: {len(security)} issues ({len(critical_sec)} critical)")
    if critical_sec:
        for s in critical_sec[:3]:
            lines.append(f"#   SECRET: {s.message} en {s.file}:{s.line}")


def _append_token_summary(lines: list[str], token_report: TokenReport) -> None:
    """Agrega el resumen de tokens y eficiencia al mensaje."""
    lines.append("")
    lines.append("# Token Report:")
    lines.append(f"#   Input: {token_report.tokens_input_total:,} tokens")
    lines.append(f"#   Output: {token_report.tokens_output_total:,} tokens")
    if token_report.eficiencia:
        for k, v in token_report.eficiencia.items():
            lines.append(f"#   {k}: {v}")


def prepare_commit(
    bugs: list[BugFinding],
    security: list[SecurityFinding],
    token_report: TokenReport,
    docs_staleness: list[DocsStaleness],
) -> str:
    """Phase 5: Prepare a suggested commit message."""
    categories = _classify_changes()
    lines: list[str] = []
    sep = "\u2500" if _supports_unicode() else "-"
    lines.append("")
    lines.append(f"# {sep * 67}")
    lines.append("#  End of Iteration - Suggested Commit Message")
    lines.append(f"# {sep * 67}")
    lines.append("")
    commit_short = f"{_commit_type(categories)}: {', '.join(_short_desc_parts(categories))}"
    lines.append(commit_short)
    lines.append("")
    _append_change_summary(lines, categories)
    _append_bug_summary(lines, bugs)
    _append_security_summary(lines, security)
    lines.extend(["", f"# Docs: {len(docs_staleness)} archivos desactualizados"])
    _append_token_summary(lines, token_report)
    lines.extend([
        "", f"# {sep * 67}",
        "#  LINES STARTING WITH '#' WILL BE STRIPPED.",
        "#  Edit this message or accept as-is.",
        f"# {sep * 67}", "",
    ])
    return "\n".join(lines)


def _check_env_not_staged() -> bool:
    """Verificar que .env no esta en staging."""
    try:
        result = subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            capture_output=True, text=True, timeout=15, cwd=str(PROJECT_ROOT), check=False,
        )
        if result.returncode == 0:
            staged = [f.strip() for f in result.stdout.split("\n") if f.strip()]
            env_staged = [f for f in staged if f == ".env" or f.endswith(".env")]
            if env_staged:
                _safe_print(f"    {_err('[BLOCKED]')} .env en staging! Quita con: git reset HEAD .env")
                return False
        return True
    except Exception:  # noqa: BLE001
        return True


def _check_secrets_in_diff() -> bool:
    """Verificar que no hay tokens/secrets en el diff."""
    try:
        result = subprocess.run(
            ["git", "diff", "--cached"],
            capture_output=True, text=True, timeout=30, cwd=str(PROJECT_ROOT), check=False,
        )
        if result.returncode != 0:
            return True
        diff_text = result.stdout
        secret_patterns = [
            r'sk-[a-zA-Z0-9]{20,}', r'ghp_[a-zA-Z0-9]{36}',
            r'gho_[a-zA-Z0-9]{36}', r'xox[bpras]-[a-zA-Z0-9\-]+',
            r'AKIA[0-9A-Z]{16}', r'-----BEGIN\s+(RSA |EC |)?PRIVATE KEY-----',
        ]
        found = []
        for pattern in secret_patterns:
            matches = re.findall(pattern, diff_text)
            for m in matches:
                masked = m[:8] + "..." if len(m) > 8 else m
                found.append(masked)
        if found:
            _safe_print(f"    {_err('[BLOCKED]')} Secreto(s) detectado(s) en el diff!")
            for s in found[:5]:
                _safe_print(f"      {_err('[SECRET]')} {s}")
            _safe_print(f"    {_warn('[SUGGEST]')} Remueve los secretos antes de commitear.")
            return False
        return True
    except Exception:  # noqa: BLE001
        return True


def _do_git_commit(commit_msg: str) -> bool:
    """Execute git commit and git push."""
    try:
        msg_path = Path(HARNESS_ROOT) / ".commit_msg.tmp"
        Path(msg_path).write_text(commit_msg, encoding="utf-8")

        result = subprocess.run(
            ["git", "commit", "-F", str(msg_path)],
            capture_output=True, text=True, timeout=30, cwd=str(PROJECT_ROOT), check=False,
        )
        if msg_path.exists():
            msg_path.unlink()
        if result.returncode != 0:
            _safe_print(f"    {_err('[ERROR]')} Commit fallo: {result.stderr.strip()}")
            return False
        _safe_print(f"    {_ok('[OK]')} Commit exitoso: {result.stdout.strip()}")

        push_result = subprocess.run(
            ["git", "push"],
            capture_output=True, text=True, timeout=60, cwd=str(PROJECT_ROOT), check=False,
        )
        if push_result.returncode != 0:
            _safe_print(f"    {_warn('[WARN]')} Push fallo: {push_result.stderr.strip()}")
            _safe_print(f"    {_warn('[WARN]')} Haz push manual: git push")
            return True
        _safe_print(f"    {_ok('[OK]')} Push exitoso")
        return True
    except Exception as exc:  # noqa: BLE001
        _safe_print(f"    {_err('[ERROR]')} Error en commit/push: {exc}")
        return False


def _edit_commit_message(commit_msg: str) -> None:
    """Abre el editor para editar el mensaje de commit y lo aplica."""
    _safe_print(f"  {_cyan('[EDIT]')} Abriendo editor para modificar el mensaje...")
    msg_path = Path(HARNESS_ROOT) / ".commit_msg_edit.tmp"
    try:
        Path(msg_path).write_text(commit_msg, encoding="utf-8")
        editor = os.environ.get("EDITOR", "")
        if not editor:
            editor = "notepad" if sys.platform == "win32" else "vim"
        subprocess.run([editor, str(msg_path)], cwd=str(PROJECT_ROOT), check=False)
        edited_msg = Path(msg_path).read_text(encoding="utf-8")
        if edited_msg.strip():
            _do_git_commit(edited_msg)
        else:
            _safe_print(f"  {_warn('[SKIP]')} Mensaje vacio, commit cancelado.")
    except Exception as exc:  # noqa: BLE001
        _safe_print(f"  {_err('[ERROR]')} Error al editar: {exc}")
    finally:
        if msg_path.exists():
            msg_path.unlink()


def interactive_commit(commit_msg: str) -> None:
    """Phase 5: Commit Seguro — interactive commit flow."""
    _print_banner("FASE 5: Commit Seguro", "\U0001F4DD")
    if not _check_env_not_staged():
        _safe_print(f"\n    {_err('[ABORT]')} .env en staging. Corrige y vuelve a intentar.")
        return
    if not _check_secrets_in_diff():
        _safe_print(f"\n    {_err('[ABORT]')} Secretos en el diff. Corrige y vuelve a intentar.")
        return
    _safe_print(commit_msg)
    _safe_print()
    while True:
        try:
            response = input(f"  {_bold('?')} {_cyan('¿Commit?')} [Y/n/--edit] ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            _safe_print(f"\n  {_warn('[SKIP]')} Commit cancelado.")
            return
        if response in ("", "y", "yes"):
            _safe_print(f"  {_cyan('[COMMIT]')} Ejecutando commit y push...")
            _do_git_commit(commit_msg)
            break
        if response in ("n", "no"):
            _safe_print(f"  {_warn('[SKIP]')} Commit cancelado por el usuario.")
            break
        if response == "--edit":
            _edit_commit_message(commit_msg)
            break
        _safe_print("  Opcion invalida. Responde Y, n, o --edit.")
