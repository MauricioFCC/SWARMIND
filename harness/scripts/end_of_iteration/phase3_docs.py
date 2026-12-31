"""
Phase 3: Documentation Update — check staleness and auto-regenerate.
"""
from __future__ import annotations

import sys
from pathlib import Path

from .config import (
    HARNESS_ROOT,
    DocsStaleness,
    _cyan,
    _err,
    _has_changed_files_in_dir,
    _ok,
    _safe_print,
    _warn,
)


def _stale_item(module_path: str, docs_path: str, message: str) -> DocsStaleness:
    """Crea un DocsStaleness de tipo outdated."""
    return DocsStaleness(
        module_path=module_path,
        docs_path=docs_path,
        staleness_type="outdated",
        message=message,
    )


def _regenerate_llms(dry_run: bool) -> int:
    """Regenera llms.txt si no es dry-run; devuelve 1 si actualizo."""
    if dry_run:
        _safe_print(f"    {_cyan('[DRY-RUN]')} Regeneraria llms.txt (cambios en memory_rag/)")
        return 0
    try:
        sys.path.insert(1, str(HARNESS_ROOT.parent))
        sys.path.insert(1, str(HARNESS_ROOT))
        from harness.scripts.generate_llms_txt import generate_llms_txt
        generate_llms_txt()
        _safe_print(f"    {_ok('[OK]')} llms.txt regenerado (cambios en memory_rag/)")
        return 1
    except Exception as exc:  # noqa: BLE001
        _safe_print(f"    {_err('[ERROR]')} No se pudo regenerar llms.txt: {exc}")
        return 0


def _check_memory_rag(
    py_changed: list[str], staleness: list[DocsStaleness], dry_run: bool
) -> int:
    """Marca memory_rag como stale y regenera llms.txt si cambio."""
    if not _has_changed_files_in_dir(py_changed, "harness/memory_rag/"):
        return 0
    staleness.append(_stale_item(
        "harness/memory_rag/", "harness/docs/llms.txt",
        "Archivos .py en memory_rag/ cambiaron → regenerar llms.txt",
    ))
    return _regenerate_llms(dry_run)


def _check_review_dir(
    py_changed: list[str],
    staleness: list[DocsStaleness],
    prefix: str,
    docs_path: str,
    message: str,
    review_line: str,
) -> int:
    """Marca stale un directorio que requiere revision manual."""
    if not _has_changed_files_in_dir(py_changed, prefix):
        return 0
    staleness.append(_stale_item(prefix, docs_path, message))
    _safe_print(review_line)
    return 1


def _check_agent_docs(agent_changed: list[str], staleness: list[DocsStaleness]) -> int:
    """Marca AGENTS.md como stale si cambiaron agentes."""
    if not agent_changed:
        return 0
    staleness.append(_stale_item(
        ".opencode/agents/", "harness/AGENTS.md",
        "Agentes en .opencode/agents/ cambiaron → actualizar AGENTS.md",
    ))
    names = ", ".join(Path(a).stem for a in agent_changed[:5])
    _safe_print(f"    {_warn('[REVIEW]')} Agentes modificados: {names} — AGENTS.md requiere revision manual")
    return 1


def check_and_update_docs(changed_files: list[str], dry_run: bool = False) -> tuple[list[DocsStaleness], int]:
    """Phase 3: Check documentation staleness and auto-update based on changed dirs."""
    staleness: list[DocsStaleness] = []
    updated_count = 0
    if not changed_files:
        return staleness, updated_count
    py_changed = [f for f in changed_files if f.endswith(".py")]
    agent_changed = [f for f in changed_files if f.startswith(".opencode/agents/") and f.endswith(".md")]
    updated_count += _check_memory_rag(py_changed, staleness, dry_run)
    updated_count += _check_review_dir(
        py_changed, staleness, "harness/model_router/", "harness/README.md",
        "Archivos .py en model_router/ cambiaron → actualizar README.md",
        f"    {_warn('[REVIEW]')} model_router/ cambio — README.md requiere revision manual",
    )
    updated_count += _check_review_dir(
        py_changed, staleness, "harness/orchestrator/", "harness/README.md",
        "Archivos .py en orchestrator/ cambiaron → actualizar README.md",
        f"    {_warn('[REVIEW]')} orchestrator/ cambio — README.md requiere revision manual",
    )
    updated_count += _check_agent_docs(agent_changed, staleness)
    return staleness, updated_count
