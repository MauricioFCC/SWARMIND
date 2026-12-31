"""Implementacion de instalacion/estado del hook pre-commit.

Submodulo de ``install_hooks.py`` (SP-18): paths, helpers, plantilla y
operaciones install/uninstall/status. La fachada re-exporta la API.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import stat
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

if __package__:
    from .install_hooks_template import _LOCAL_HOOK_TEMPLATE
else:
    from install_hooks_template import _LOCAL_HOOK_TEMPLATE  # type: ignore[no-redef]

logger = logging.getLogger(__name__)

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
    "show_status",
    "uninstall_hook",
]

# ── Paths (relative to this installer script) ──────────────────────────
_HERE = Path(__file__).resolve().parent            # harness/scripts/
_HARNESS_ROOT = _HERE.parent                        # harness/
_PROJECT_ROOT = _HARNESS_ROOT.parent                # project root (where .git lives)

def _resolve_hooks_dir(hooks_path_override: str | None = None) -> Path:
    """Resuelve el directorio de hooks EFECTIVO de git.

    Git ignora ``.git/hooks`` por completo cuando ``core.hooksPath`` esta
    definido; ``install.ps1``/``install.sh`` lo fijan a ``.githooks`` (para el
    pre-push que protege los ADR). Sin esto, el pre-commit se escribia en
    ``.git/hooks`` y git NUNCA lo ejecutaba (hook inerte).

    Args:
        hooks_path_override: Fuerza el valor de ``core.hooksPath`` (tests);
            ``None`` lo lee con ``git config``.

    Returns:
        Ruta absoluta del directorio de hooks efectivo.
    """
    rel = hooks_path_override
    if rel is None:
        try:
            result = subprocess.run(
                ["git", "config", "--get", "core.hooksPath"],
                capture_output=True, text=True, timeout=10,
                cwd=str(_PROJECT_ROOT), check=False,
            )
            rel = result.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            rel = ""
    if rel:
        candidate = Path(rel)
        return candidate if candidate.is_absolute() else (_PROJECT_ROOT / candidate)
    return _PROJECT_ROOT / ".git" / "hooks"


_HOOKS_DIR = _resolve_hooks_dir()
_HOOK_PATH = _HOOKS_DIR / "pre-commit"
_BACKUP_PATH = _HOOKS_DIR / "pre-commit.Swarmind.bak"
_STATUS_PATH = _HARNESS_ROOT / "db" / ".hook_status.json"

# ── Self-contained hook template ──────────────────────────────────────
# This script is written into .git/hooks/pre-commit.
# It uses ONLY stdlib, resolves paths relative to __file__, and is
# fully autonomous — no external template dependency.


# ── ANSI colours ──────────────────────────────────────────────────────
_RED = "\033[91m"
_GREEN = "\033[92m"
_YELLOW = "\033[93m"
_CYAN = "\033[96m"
_BOLD = "\033[1m"
_RESET = "\033[0m"


def _ok(msg: str) -> str:
    return f"{_GREEN}{msg}{_RESET}"


def _warn(msg: str) -> str:
    return f"{_YELLOW}{msg}{_RESET}"


def _err(msg: str) -> str:
    return f"{_RED}{msg}{_RESET}"


def _bold(msg: str) -> str:
    return f"{_BOLD}{msg}{_RESET}"


def _cyan(msg: str) -> str:
    return f"{_CYAN}{msg}{_RESET}"


def _print(*args: Any, **kwargs: Any) -> None:
    """Print with Unicode fallback (replaces non-encodable chars)."""
    try:
        print(*args, **kwargs)
    except UnicodeEncodeError:
        safe_args = []
        for arg in args:
            if isinstance(arg, str):
                arg = (arg.replace("\u2014", "--")
                       .replace("\u2013", "-")
                       .replace("\u2500", "-")
                       .replace("\u2502", "|")
                       .replace("\u2514", "+")
                       .replace("\u250c", "+")
                       .replace("\u2510", "+")
                       .replace("\u2518", "+")
                       .replace("\u2018", "'")
                       .replace("\u2019", "'")
                       .replace("\u201c", '"')
                       .replace("\u201d", '"')
                       .replace("\u2026", "...")
                       .replace("\u00a0", " "))
            safe_args.append(arg)
        print(*safe_args, **kwargs)


# ── Helpers ───────────────────────────────────────────────────────────

def _is_git_repo() -> bool:
    """Check if PROJECT_ROOT is inside a git repository."""
    return (_PROJECT_ROOT / ".git").is_dir()


def _save_status(installed: bool, timestamp: str = "") -> None:
    """Persist hook installation metadata to JSON (informational only).

    Portabilidad (ADR-0035): hook_path se guarda RELATIVO al proyecto para
    no exponer rutas absolutas ni el nombre de usuario de la máquina.
    """
    status_dir = _STATUS_PATH.parent
    status_dir.mkdir(parents=True, exist_ok=True)
    status = {
        "installed": installed,
        "timestamp": timestamp or datetime.now(UTC).isoformat(),
        "hook_path": os.path.relpath(_HOOK_PATH, _PROJECT_ROOT),
    }
    with open(_STATUS_PATH, "w", encoding="utf-8") as f:
        json.dump(status, f, indent=2)


def _load_status() -> dict[str, Any]:
    """Load hook installation metadata. Returns empty-safe dict."""
    if not _STATUS_PATH.exists():
        return {"installed": False, "timestamp": "", "hook_path": ""}
    try:
        with open(_STATUS_PATH, "r", encoding="utf-8") as f:
            status = cast(dict[str, Any], json.load(f))
        status.setdefault("hook_path", "")
        return status
    except (json.JSONDecodeError, Exception):  # noqa: BLE001
        return {"installed": False, "timestamp": "", "hook_path": ""}


def _is_hook_ours(hook_path: Path = _HOOK_PATH) -> bool:
    """Return True if the existing hook was generated by this installer."""
    if not hook_path.exists():
        return False
    try:
        content = hook_path.read_text(encoding="utf-8", errors="ignore")
        return "PRE-COMMIT HOOK" in content
    except Exception:  # noqa: BLE001
        return False


def _is_legacy_hook(hook_path: Path = _HOOK_PATH) -> bool:
    """Return True if the existing hook is a legacy (template-bound) hook.

    Legacy hooks contain the *old* ``Swarmind Harness`` marker but do
    **not** contain the new ``PRE-COMMIT HOOK`` marker.
    """
    if not hook_path.exists():
        return False
    try:
        content = hook_path.read_text(encoding="utf-8", errors="ignore")
        return "Swarmind Harness" in content and "PRE-COMMIT HOOK" not in content
    except Exception:  # noqa: BLE001
        return False


def _prompt_yes_no(prompt: str, default: str = "Y") -> bool:
    """Prompt interactively for a yes/no answer."""
    suffix = " [Y/n]: " if default == "Y" else " [y/N]: "
    try:
        answer = input(prompt + suffix).strip().lower()
        if default == "Y":
            return answer in ("", "y", "yes")
        else:
            return answer in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        return default == "Y"


# ── Public API ────────────────────────────────────────────────────────

def _backup_existing_hook() -> bool:
    """Respalda el hook existente o migra el legacy; False si se cancela."""
    if not _HOOK_PATH.exists():
        _print(f"  {_ok('[OK]')} No había hook previo.")
        return True
    if _is_legacy_hook():
        _print()
        _print(f"  {_warn('[!]')} Se detectó un hook legacy apuntando al template Swarmind.")
        _print(f"  {_warn('[!]')} Este hook deja de funcionar si el template se mueve o elimina.")
        _print()
        if not _prompt_yes_no("  ¿Migrar a hook local autocontenido?", default="Y"):
            _print(f"  {_warn('[!]')} Cancelado por el usuario.")
            return False
        _print(f"  {_ok('[OK]')} Migrando a hook local...")
        if not _BACKUP_PATH.exists():
            shutil.copy2(str(_HOOK_PATH), str(_BACKUP_PATH))
            _print(f"  {_ok('[OK]')} Hook legacy respaldado: {_BACKUP_PATH}")
        return True
    if not _BACKUP_PATH.exists():
        shutil.copy2(str(_HOOK_PATH), str(_BACKUP_PATH))
        _print(f"  {_ok('[OK]')} Hook anterior respaldado: {_BACKUP_PATH}")
    else:
        _print(f"  {_warn('[WARN]')} Backup ya existe: {_BACKUP_PATH}")
    return True


def _write_hook() -> bool:
    """Escribe el hook local y persiste el estado; True si tuvo exito."""
    try:
        Path(_HOOK_PATH).write_text(_LOCAL_HOOK_TEMPLATE, encoding="utf-8", newline="\n")
        if sys.platform != "win32":
            st = os.stat(_HOOK_PATH)
            os.chmod(_HOOK_PATH, st.st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        _save_status(True)
        _print()
        _print(f"  {_ok('[OK]')} Hook LOCAL instalado: {_HOOK_PATH}")
        _print()
        _print(f"  {_bold('Hook autocontenido — no depende de rutas externas.')}")
        _print(f"  {_bold('En cada commit ejecutará (modo rápido):')}")
        _print("    harness/scripts/end_of_iteration.py --pre-commit --quick")
        _print()
        _print("  Para saltar el hook: git commit --no-verify")
        return True
    except Exception as exc:  # noqa: BLE001
        _print(f"  {_err('[ERROR]')} No se pudo escribir el hook: {exc}")
        return False


def install_hook() -> bool:
    """Install the self-contained local pre-commit hook."""
    if not _is_git_repo():
        _print(f"  {_err('[ERROR]')} No es un repositorio Git: {_PROJECT_ROOT}")
        return False
    _HOOKS_DIR.mkdir(parents=True, exist_ok=True)
    if not _backup_existing_hook():
        return False
    return _write_hook()


def uninstall_hook() -> bool:
    """Uninstall the pre-commit hook and restore backup if available."""
    if not _is_git_repo():
        _print(f"  {_err('[ERROR]')} No es un repositorio Git: {_PROJECT_ROOT}")
        return False

    if not _HOOK_PATH.exists() and not _BACKUP_PATH.exists():
        _print(f"  {_warn('[WARN]')} No hay hook instalado ni backup.")
        _save_status(False)
        return True

    is_ours = _is_hook_ours()

    # Restore backup if present
    if _BACKUP_PATH.exists():
        shutil.copy2(str(_BACKUP_PATH), str(_HOOK_PATH))
        _BACKUP_PATH.unlink()
        _print(f"  {_ok('[OK]')} Hook original restaurado desde backup.")
    elif is_ours:
        _HOOK_PATH.unlink()
        _print(f"  {_ok('[OK]')} Hook eliminado (no había backup previo).")
    else:
        _print(f"  {_warn('[WARN]')} El hook actual no fue instalado por Swarmind Harness.")
        _print(f"  {_warn('[WARN]')} No se modificó. Backup disponible: {_BACKUP_PATH}")
        return False

    _save_status(False)
    _print(f"  {_ok('[OK]')} Hook desinstalado exitosamente.")
    return True


def _get_last_run_info() -> str | None:
    """Try to obtain the last hook execution timestamp."""
    # 1. Check status file
    status = _load_status()
    if status.get("last_run"):
        return cast(str, status["last_run"])

    # 2. Fallback: git reflog for hook file changes
    try:
        result = subprocess.run(
            ["git", "log", "--oneline", "-1", "--format=%ci", "--",
             os.path.relpath(_HOOK_PATH, _PROJECT_ROOT)],
            capture_output=True, text=True, timeout=10, cwd=str(_PROJECT_ROOT), check=False,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except Exception as _exc:  # noqa: BLE001
        logger.warning("install_hooks: %s", _exc)
    return None


def _classify_hook() -> str:
    """Classify the current hook file: local | legacy | foreign | none."""
    if not _HOOK_PATH.exists():
        return "none"
    try:
        content = _HOOK_PATH.read_text(encoding="utf-8", errors="ignore")
        if "PRE-COMMIT HOOK" in content:
            return "local"
        if "Swarmind Harness" in content:
            return "legacy"
        return "foreign"
    except Exception:  # noqa: BLE001
        return "foreign"


def _print_hook_state(hook_type: str) -> None:
    """Imprime el estado del hook segun su clasificacion."""
    if hook_type == "local":
        _print(f"  Estado:   {_ok('INSTALADO (LOCAL)')}")
    elif hook_type == "legacy":
        _print(f"  Estado:   {_warn('INSTALADO (LEGACY)')}")
        _print(f"  {_warn('  -> Migrar: python harness/scripts/install_hooks.py --install')}")
    elif hook_type == "foreign":
        _print(f"  Estado:   {_warn('OTRO HOOK')} (no de Swarmind Harness)")
    else:
        _print(f"  Estado:   {_cyan('NO INSTALADO')}")


def _print_last_run(status: dict[str, Any], installed: bool) -> None:
    """Imprime la ultima ejecucion y la fecha de instalacion si existen."""
    last_run = _get_last_run_info()
    if last_run:
        _print(f"  Último:   {last_run}")
    elif installed:
        _print(f"  Último:   {_warn('Sin ejecuciones registradas')}")
    last_status_update = status.get("timestamp", "")
    if last_status_update:
        try:
            dt = datetime.fromisoformat(last_status_update)
            _print(f"  Instalado: {dt.strftime('%Y-%m-%d %H:%M:%S')}")
        except (ValueError, TypeError) as exc:
            logger.debug(
                "install_hooks: timestamp de estado invalido %r (%s)",
                last_status_update,
                exc,
            )


def show_status() -> None:
    """Display the current hook installation status."""
    status = _load_status()
    installed = status.get("installed", False)
    hook_type = _classify_hook()
    backup_exists = _BACKUP_PATH.exists()
    is_git = _is_git_repo()
    _print()
    _print(f"  {_bold('Estado del Hook Pre-Commit')}")
    _print(f"  {'─' * 50}")
    if not is_git:
        _print(f"  {_err('[ERROR]')} No es un repositorio Git.")
        return
    _print_hook_state(hook_type)
    _print(f"  Ruta:     {_HOOK_PATH}")
    _print(f"  Backup:   {'SI' if backup_exists else 'NO'}")
    _print(f"  Git repo: {'SI' if is_git else 'NO'}")
    _print_last_run(status, installed)
    _print()
    _print("  Comandos:")
    _print("    python harness/scripts/install_hooks.py --install")
    _print("    python harness/scripts/install_hooks.py --uninstall")
    _print("    python harness/scripts/install_hooks.py --status")
    _print()
