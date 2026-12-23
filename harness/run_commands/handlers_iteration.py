"""run_commands handlers de iteracion (end-of-iteration)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import harness.run_commands as _rc


def _parse_iteration_flags(cmd: str) -> dict[str, bool]:
    """Parse flags from a !iteration end command."""
    flags = {
        "skip_bugs": False, "skip_sec": False, "skip_docs": False,
        "dry_run": False, "quick": False, "auto": False,
    }
    parts = cmd.split()
    if "--dry-run" in parts:
        flags["dry_run"] = True
    if "--skip-bugs" in parts:
        flags["skip_bugs"] = True
    if "--skip-sec" in parts:
        flags["skip_sec"] = True
    if "--skip-docs" in parts:
        flags["skip_docs"] = True
    if "--quick" in parts:
        flags["quick"] = True
    if "--auto" in parts:
        flags["auto"] = True
    return flags

def _handle_iteration_end(cmd: str, harness_root: Any, quick_fn: Any = None, auto_fn: Any = None) -> None:
    """Handle ``!iteration end [--dry-run] [--skip-bugs] [--skip-sec] [--skip-docs] [--quick] [--auto]``.

    Args:
        cmd: Comando completo.
        harness_root: Raiz del harness.
        quick_fn: Handler rapido inyectado (DI para tests hermeticos;
            default: el real del modulo).
        auto_fn: Handler automatico inyectado (DI para tests hermeticos;
            default: el real del modulo).
    """
    flags = _parse_iteration_flags(cmd)
    if _dispatch_iteration_shortcut(flags, cmd, harness_root, quick_fn, auto_fn):
        return
    _log_iteration_plan(flags)
    _rc.sys.path.insert(1, str(harness_root.parent))
    from harness.scripts.end_of_iteration import run_pipeline
    run_pipeline(
        skip_bugs=flags["skip_bugs"], skip_security=flags["skip_sec"],
        skip_docs=flags["skip_docs"], dry_run=flags["dry_run"],
    )


def _dispatch_iteration_shortcut(
    flags: dict[str, bool],
    cmd: str,
    harness_root: Any,
    quick_fn: Any,
    auto_fn: Any,
) -> bool:
    """Ejecuta quick/auto (DI o late-binding); True si manejo el comando."""
    if flags["quick"]:
        if quick_fn is not None:
            quick_fn(cmd, harness_root)
        else:
            _rc._get_pkg_attr(
                "_handle_iteration_quick", _handle_iteration_quick
            )(cmd, harness_root)
        return True
    if flags["auto"]:
        if auto_fn is not None:
            auto_fn(cmd, harness_root)
        else:
            _rc._get_pkg_attr(
                "_handle_iteration_auto", _handle_iteration_auto
            )(cmd, harness_root)
        return True
    return False


def _log_iteration_plan(flags: dict[str, bool]) -> None:
    """Registra el plan de ejecucion de fin de iteracion.

    Args:
        flags: Flags parseados por ``_parse_iteration_flags``.
    """
    _rc.logger.info("[Harness] Iniciando pipeline de fin de iteracion...")
    if flags["dry_run"]:
        _rc.logger.info("[Harness] Modo DRY-RUN — no se modificaran archivos")
    if any([flags["skip_bugs"], flags["skip_sec"], flags["skip_docs"]]):
        skips = []
        if flags["skip_bugs"]:
            skips.append("bugs")
        if flags["skip_sec"]:
            skips.append("security")
        if flags["skip_docs"]:
            skips.append("docs")
        _rc.logger.info(f"[Harness] Fases saltadas: {', '.join(skips)}")

def _handle_iteration_quick(cmd: str = "", harness_root: Any = None) -> None:
    """Handle ``!iteration quick`` or ``!iteration end --quick``.

    Modo rápido: solo bugs + tokens, salta security y docs.
    """
    _rc.sys.path.insert(1, str(Path(__file__).resolve().parent.parent.parent))
    from harness.scripts.end_of_iteration import run_quick_pipeline
    run_quick_pipeline()

def _handle_iteration_auto(cmd: str = "", harness_root: Any = None) -> None:
    """Handle ``!iteration auto`` or ``!iteration end --auto``.

    Modo automático: pipeline completo + commit si no hay criticals.
    """
    _rc.sys.path.insert(1, str(Path(__file__).resolve().parent.parent.parent))
    from harness.scripts.end_of_iteration import run_auto_pipeline
    run_auto_pipeline()

def _handle_iteration_report() -> None:
    """Handle ``!iteration report`` — shows the last saved iteration report."""
    from harness.scripts.end_of_iteration import print_last_report
    print_last_report()

def _handle_iteration_history(cmd: str) -> None:
    """Handle ``!iteration history [--all]`` — muestra timeline de iteraciones."""
    from harness.scripts.end_of_iteration import show_iteration_history
    parts = cmd.split()
    if "--all" in parts:
        show_iteration_history(limit=0)  # 0 = sin límite
    else:
        show_iteration_history(limit=10)

def _handle_iteration_diff(cmd: str) -> None:
    """Handle ``!iteration diff [--last] [--n <num>]`` — muestra detalle de iteración.

    Ejemplos:
        !iteration diff            → última iteración
        !iteration diff --last     → última iteración
        !iteration diff --n 2      → penúltima iteración
        !iteration diff --n 3      → antepenúltima iteración
    """
    from harness.scripts.end_of_iteration import show_iteration_diff
    parts = cmd.split()

    n = 1  # default: última
    if "--n" in parts:
        idx = parts.index("--n")
        if idx + 1 < len(parts):
            try:
                n = max(1, int(parts[idx + 1]))
            except (ValueError, IndexError):
                n = 1
    # --last también es 1 (default)
    show_iteration_diff(n=n)

__all__ = [
    "_handle_iteration_auto",
    "_handle_iteration_diff",
    "_handle_iteration_end",
    "_handle_iteration_history",
    "_handle_iteration_quick",
    "_handle_iteration_report",
    "_parse_iteration_flags",
]
