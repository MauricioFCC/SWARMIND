"""
install_hooks.py — Git pre-commit hook installer for the Swarmind Harness.

Installs a **self-contained local** pre-commit hook that runs the
end-of-iteration pipeline. The hook is project-local and does NOT
depend on any external Swarmind template path or symlink.

Usage:
    python harness/scripts/install_hooks.py --install     # Install hook
    python harness/scripts/install_hooks.py --uninstall   # Uninstall hook
    python harness/scripts/install_hooks.py --status      # Show hook status
"""
from __future__ import annotations

import argparse
import json  # noqa: F401
import logging  # noqa: F401
import os  # noqa: F401
import shutil  # noqa: F401
import stat  # noqa: F401
import subprocess  # noqa: F401
import sys  # noqa: F401
from datetime import UTC, datetime  # noqa: F401
from pathlib import Path  # noqa: F401

if __package__:
    from .install_hooks_ops import (
        _BACKUP_PATH,
        _BOLD,
        _CYAN,
        _GREEN,
        _HARNESS_ROOT,
        _HERE,
        _HOOK_PATH,
        _HOOKS_DIR,
        _LOCAL_HOOK_TEMPLATE,
        _PROJECT_ROOT,
        _RED,
        _RESET,
        _STATUS_PATH,
        _YELLOW,
        _bold,
        _classify_hook,
        _cyan,
        _err,
        _get_last_run_info,
        _is_git_repo,
        _is_hook_ours,
        _is_legacy_hook,
        _load_status,
        _ok,
        _print,
        _prompt_yes_no,
        _resolve_hooks_dir,
        _save_status,
        _warn,
        install_hook,
        logger,
        show_status,
        uninstall_hook,
    )
else:
    from install_hooks_ops import (  # type: ignore[no-redef]
        _BACKUP_PATH,
        _BOLD,
        _CYAN,
        _GREEN,
        _HARNESS_ROOT,
        _HERE,
        _HOOK_PATH,
        _HOOKS_DIR,
        _LOCAL_HOOK_TEMPLATE,
        _PROJECT_ROOT,
        _RED,
        _RESET,
        _STATUS_PATH,
        _YELLOW,
        _bold,
        _classify_hook,
        _cyan,
        _err,
        _get_last_run_info,
        _is_git_repo,
        _is_hook_ours,
        _is_legacy_hook,
        _load_status,
        _ok,
        _print,
        _prompt_yes_no,
        _resolve_hooks_dir,
        _save_status,
        _warn,
        install_hook,
        logger,
        show_status,
        uninstall_hook,
    )

#: Re-export explicito de la API historica (mypy no infiere re-exports).
__all__ = [
    "_BACKUP_PATH",
    "_BOLD",
    "_CYAN",
    "_GREEN",
    "_HARNESS_ROOT",
    "_HERE",
    "_HOOKS_DIR",
    "_HOOK_PATH",
    "_LOCAL_HOOK_TEMPLATE",
    "_PROJECT_ROOT",
    "_RED",
    "_RESET",
    "_STATUS_PATH",
    "_YELLOW",
    "_bold",
    "_classify_hook",
    "_cyan",
    "_err",
    "_get_last_run_info",
    "_is_git_repo",
    "_is_hook_ours",
    "_is_legacy_hook",
    "_load_status",
    "_ok",
    "_print",
    "_prompt_yes_no",
    "_resolve_hooks_dir",
    "_save_status",
    "_warn",
    "install_hook",
    "logger",
    "main",
    "show_status",
    "uninstall_hook",
]


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Install/Uninstall/Check Git pre-commit hook for Swarmind Harness",
    )
    parser.add_argument("--install", action="store_true", help="Install the pre-commit hook")
    parser.add_argument("--uninstall", action="store_true", help="Uninstall the pre-commit hook")
    parser.add_argument("--status", action="store_true", help="Show hook installation status")
    args = parser.parse_args()

    if args.install:
        install_hook()
    elif args.uninstall:
        uninstall_hook()
    elif args.status:
        show_status()
    else:
        parser.print_help()


__all__ = [
    "install_hook",
    "main",
    "show_status",
    "uninstall_hook",
]


if __name__ == "__main__":
    main()
