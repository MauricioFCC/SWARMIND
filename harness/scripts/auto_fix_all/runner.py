"""auto_fix_all runner — orquestador principal ``fix_file`` y ``main``.

Extraccion mecanica del modulo original
``harness/scripts/auto_fix_all.py`` (sin cambios de logica ni firmas):
el CLI exacto (main con --dry-run) se preserva en ``__main__.py``.
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

from .constants import PROJECT_ROOT, SCOPES
from .docstrings import _fix_missing_docstrings
from .prints import _ensure_logger_setup, _replace_print_with_logging
from .todos import _fix_todos
from .typehints import _fix_missing_type_hints

logger = logging.getLogger("harness.scripts.auto_fix_all")


# =============================================================================
# Main orchestrator
# =============================================================================

def _apply_python_fixes(
    content: str, filepath: Path, stats: dict[str, int]
) -> str:
    """Aplica fixes de prints, type hints y docstrings a un archivo .py."""
    content, pcount = _replace_print_with_logging(content, str(filepath))
    if pcount > 0:
        content = _ensure_logger_setup(content, str(filepath))
    stats["prints_to_logging"] = pcount
    content, tcount = _fix_missing_type_hints(content, str(filepath))
    stats["type_hints"] = tcount
    content, dcount = _fix_missing_docstrings(content, str(filepath))
    stats["docstrings"] = dcount
    return content


def _log_fix_result(
    content: str,
    original_content: str,
    filepath: Path,
    rel_path: str,
    dry_run: bool,
    stats: dict[str, int],
) -> None:
    """Registra el resultado del fix o escribe el archivo modificado."""
    pcount = stats["prints_to_logging"]
    tcount = stats["type_hints"]
    dcount = stats["docstrings"]
    tocount = stats["todos"]
    if content != original_content:
        detail = f"print={pcount} hints={tcount} docstrings={dcount} todos={tocount}"
        if dry_run:
            logger.info(f"  [DRY-RUN] {rel_path}: {detail}")
        else:
            try:
                Path(filepath).write_text(content, encoding="utf-8")
                logger.info(f"  [FIXED] {rel_path}: {detail}")
            except Exception as e:  # noqa: BLE001
                logger.warning(f"  [ERROR] {rel_path}: {e}")
    else:
        total = pcount + tcount + dcount + tocount
        if total > 0:
            logger.info(f"  [ALREADY] {rel_path}: {total} suspected (no changes needed)")


def fix_file(filepath: Path, dry_run: bool = False) -> dict[str, int]:
    """Fix all issues in a single file. Returns stats."""
    stats: dict[str, int] = {
        "prints_to_logging": 0,
        "type_hints": 0,
        "docstrings": 0,
        "todos": 0,
    }
    try:
        original_content = Path(filepath).read_text(encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        logger.warning(f"  [SKIP] {filepath.name}: {e}")
        return stats
    content = original_content
    rel_path = str(filepath.relative_to(PROJECT_ROOT))
    if ".py" in filepath.suffix:
        content = _apply_python_fixes(content, filepath, stats)
    content, tocount = _fix_todos(content, str(filepath))
    stats["todos"] = tocount
    _log_fix_result(content, original_content, filepath, rel_path, dry_run, stats)
    return stats


def _collect_py_files() -> list[Path]:
    """Recolecta los .py de los SCOPES excluyendo __pycache__."""
    py_files: list[Path] = []
    for scope in SCOPES:
        if scope.exists():
            py_files.extend(scope.rglob("*.py"))
    return [f for f in py_files if "__pycache__" not in str(f)]


def _merge_stats(total_stats: dict[str, int], stats: dict[str, int]) -> None:
    """Suma los contadores de un archivo al total acumulado."""
    for key in total_stats:
        total_stats[key] += stats[key]


def _log_summary(
    files_processed: int, files_changed: int, total_stats: dict[str, int]
) -> None:
    """Registra el resumen final del auto-fix."""
    logger.info("")
    logger.info("=" * 60)
    logger.info(f"RESUMEN: {files_processed} archivos procesados, {files_changed} modificados")
    logger.info(f"  print() → logger.info(): {total_stats['prints_to_logging']}")
    logger.info(f"  Type hints agregados:   {total_stats['type_hints']}")
    logger.info(f"  Docstrings agregados:   {total_stats['docstrings']}")
    logger.info(f"  TODO/FIXME marcados:    {total_stats['todos']}")
    logger.info("=" * 60)


def main() -> None:
    """Main."""
    dry_run = "--dry-run" in sys.argv
    if dry_run:
        logger.info("Modo DRY-RUN — no se modificaran archivos")
    else:
        logger.info("Corrigiendo bugs menores...")
    logger.info("")
    total_stats: dict[str, int] = {
        "prints_to_logging": 0,
        "type_hints": 0,
        "docstrings": 0,
        "todos": 0,
    }
    files_processed = 0
    files_changed = 0
    for filepath in _collect_py_files():
        stats = fix_file(filepath, dry_run=dry_run)
        _merge_stats(total_stats, stats)
        files_processed += 1
        if any(v > 0 for v in stats.values()):
            files_changed += 1
    _log_summary(files_processed, files_changed, total_stats)
    if dry_run:
        logger.info("\nEjecuta sin --dry-run para aplicar los cambios.")
