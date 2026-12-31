"""cli_contract.py — Contrato de CLI para agentes (cli-for-agent, Cursor).

WHAT: audita scripts para que un agente pueda manejarlos: no interactivos (o
con escape), con uso/`--help`, salida `--json`, errores accionables, `Exit:` y
`--dry-run` en operaciones destructivas.

WHY: un prompt interactivo deja al agente colgado; sin `--json` hay que parsear
prosa; sin `--dry-run` no se puede probar. Práctica `cli-for-agent` del
ecosistema de Lauren Tan (Cursor).

WHERE: `scripts/cli_audit.py`; research
`docs/research/frontier-2026-12-09-poteto-methods.md`.

Coste: O(L) por archivo con regex lineales; sin dependencias.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

logger = logging.getLogger(__name__)

#: Extensiones auditadas.
SCAN_SUFFIXES = (".py",)

#: Directorios ignorados.
SKIP_DIRS = frozenset({".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache"})

#: Tokens que indican operación destructiva.
DESTRUCTIVE = ("rmtree(", ".unlink(", "os.remove(", 'git", "push"')

#: Escapes aceptados para CLIs interactivos.
NON_INTERACTIVE_FLAGS = ("--non-interactive", "--yes")


class Severity(str, Enum):
    """Gravedad del hallazgo."""

    ERROR = "error"
    WARN = "warn"


@dataclass(frozen=True)
class CliIssue:
    """Hallazgo del contrato de CLI.

    Args:
        rule: Identificador de la regla.
        severity: ``ERROR`` bloquea al agente; ``WARN`` es deuda.
        path: Ruta del script.
        detail: Detalle legible.
    """

    rule: str
    severity: Severity
    path: str
    detail: str


def _rules_for(text: str) -> list[tuple[str, Severity, str]]:
    """Evalúa las reglas sobre el texto de un script.

    Args:
        text: Contenido del script.

    Returns:
        Lista de ``(rule, severity, detail)``.
    """
    found: list[tuple[str, Severity, str]] = []
    interactive = re.search(r"(?<![\w.])input\(|getpass\.", text) is not None
    has_escape = any(flag in text for flag in NON_INTERACTIVE_FLAGS)
    if interactive and not has_escape:
        found.append(("interactive", Severity.ERROR, "prompt sin escape no interactivo"))
    destructive = any(token in text for token in DESTRUCTIVE)
    if destructive and "--dry-run" not in text:
        found.append(("no-dry-run", Severity.WARN, "operacion destructiva sin --dry-run"))
    if "--json" not in text:
        found.append(("no-json", Severity.WARN, "sin salida legible por maquina"))
    if "Uso:" not in text and "Usage:" not in text:
        found.append(("no-usage", Severity.WARN, "docstring sin Uso:/Usage:"))
    if "Exit:" not in text and "exit code" not in text.lower():
        found.append(("no-exit", Severity.WARN, "docstring sin Exit:"))
    if "WHAT:" not in text and "parser.error" not in text:
        found.append(("no-actionable", Severity.WARN, "errores sin WHAT: ni parser.error"))
    return found


def audit_text(path: str, text: str) -> list[CliIssue]:
    """Audita el texto de un script.

    Args:
        path: Ruta usada en el hallazgo.
        text: Contenido del script.

    Returns:
        Hallazgos en orden estable.
    """
    normalized = path.replace("\\", "/")
    issues = [CliIssue(rule, severity, normalized, detail) for rule, severity, detail in _rules_for(text)]
    return sorted(issues, key=lambda item: (item.path, item.rule))


def _iter_scripts(paths: Iterable[Path]) -> Iterable[Path]:
    """Itera scripts bajo las rutas dadas.

    Args:
        paths: Archivos o directorios.

    Yields:
        Archivos ``.py``.
    """
    for root in paths:
        if root.is_file():
            if root.suffix in SCAN_SUFFIXES:
                yield root
            continue
        for candidate in root.rglob("*.py"):
            if any(part in SKIP_DIRS for part in candidate.parts):
                continue
            yield candidate


def audit_paths(paths: Iterable[Path | str]) -> list[CliIssue]:
    """Audita archivos/directorios.

    Args:
        paths: Rutas a auditar.

    Returns:
        Hallazgos ordenados.
    """
    issues: list[CliIssue] = []
    for script in _iter_scripts(Path(path) for path in paths):
        try:
            text = script.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            logger.debug("cli_contract: no se pudo leer %s: %s", script, exc)
            continue
        issues.extend(audit_text(script.as_posix(), text))
    return sorted(issues, key=lambda item: (item.path, item.rule))


def has_errors(issues: Sequence[CliIssue]) -> bool:
    """Indica si hay hallazgos ``ERROR``.

    Args:
        issues: Hallazgos.

    Returns:
        True si alguno es ERROR.
    """
    return any(item.severity is Severity.ERROR for item in issues)


def render(issues: Sequence[CliIssue]) -> str:
    """Renderiza los hallazgos como líneas legibles.

    Args:
        issues: Hallazgos.

    Returns:
        Texto (vacío si no hay).
    """
    return "\n".join(f"{item.path} [{item.rule.upper()}] {item.severity.value}: {item.detail}" for item in issues)


__all__ = [
    "CliIssue",
    "Severity",
    "audit_paths",
    "audit_text",
    "has_errors",
    "render",
]
