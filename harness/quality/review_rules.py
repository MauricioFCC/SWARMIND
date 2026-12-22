"""review_rules.py — Correcciones recurrentes convertidas en checks deterministas.

WHAT: cada comentario recurrente de review vive como una regla con un
diagnóstico accionable (WHAT/WHY/WHERE/FIX) que el agente lee **en el punto de
violación**, no en prosa que envejece.

WHY: charla *All Code Is Slop* (Lauren Tan, 2026): la prosa es la punta de la
pirámide de confianza; el ancho son las APIs y el análisis estático. Una
corrección que se repite se convierte en check o en cambio de API.

WHERE: `scripts/review_rules.py` (CLI); usable en `git diff | ...`.
Research: `docs/research/frontier-2026-12-08-slop-quality.md`.

Coste: O(L·R) con R constante (6 reglas) y memoria O(H) por hallazgo; sin red,
sin AST, sin dependencias.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

logger = logging.getLogger(__name__)

#: Extensiones que se escanean por defecto.
SCAN_SUFFIXES = (".py",)

#: Directorios que nunca se escanean.
SKIP_DIRS = frozenset({".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache"})

#: Rutas donde no aplican las reglas de producción (tests y scripts).
NON_PRODUCTION = ("tests/", "scripts/", "conftest")

#: Máximo de líneas de comentario consecutivas antes de exigir docstring/spec.
MAX_COMMENT_BLOCK = 3


class EnforcementLayer(str, Enum):
    """Capa de la pirámide inversa de confianza donde vive la regla."""

    API = "api"
    STATIC = "static"
    TYPE_TEST = "type_test"
    RUNTIME = "runtime"
    PROSE = "prose"


@dataclass(frozen=True)
class ReviewRule:
    """Regla determinista derivada de una corrección recurrente de review.

    Args:
        id: Identificador estable (RR001...).
        symptom: Comentario de review que la regla sustituye.
        layer: Capa de la pirámide donde se aplica.
        pattern: Expresión regular (se aplica al texto completo).
        message: Diagnóstico con WHAT/WHY/WHERE/FIX.
        skip_path_parts: Subcadenas de ruta donde la regla no aplica.
    """

    id: str
    symptom: str
    layer: EnforcementLayer
    pattern: re.Pattern[str]
    message: str
    skip_path_parts: tuple[str, ...] = ()


@dataclass(frozen=True)
class Finding:
    """Hallazgo de una regla en un archivo.

    Args:
        rule_id: Regla que disparó.
        path: Ruta del archivo (posix).
        line: Línea 1-based.
        message: Diagnóstico accionable.
    """

    rule_id: str
    path: str
    line: int
    message: str


def _msg(what: str, why: str, where: str, fix: str) -> str:
    """Compone un diagnóstico con los cuatro marcadores obligatorios.

    Args:
        what: Qué se detectó.
        why: Por qué importa.
        where: Dónde corregirlo.
        fix: Acción concreta.

    Returns:
        Mensaje con WHAT/WHY/WHERE/FIX.
    """
    return f"WHAT: {what} | WHY: {why} | WHERE: {where} | FIX: {fix}"


DEFAULT_RULES: tuple[ReviewRule, ...] = (
    ReviewRule(
        id="RR001",
        symptom="este except se traga el error",
        layer=EnforcementLayer.STATIC,
        pattern=re.compile(r"except[^\n]*:\s*(?:\n\s*pass\b|pass\b)"),
        message=_msg(
            "except silencioso",
            "oculta el fallo y rompe ERR/FST",
            "bloque except",
            "captura la excepcion concreta y registra o relanza",
        ),
    ),
    ReviewRule(
        id="RR002",
        symptom="no uses print en el harness",
        layer=EnforcementLayer.STATIC,
        pattern=re.compile(r"^\s*print\(", re.MULTILINE),
        message=_msg(
            "print en codigo de harness",
            "no es observable ni estructurado",
            "usa logger o la salida del CLI",
            "sustituye print por logger.info/warning con contexto",
        ),
        skip_path_parts=NON_PRODUCTION,
    ),
    ReviewRule(
        id="RR003",
        symptom="no toques sys.path a mano",
        layer=EnforcementLayer.STATIC,
        pattern=re.compile(r"\bsys\.path\.(?:insert|append)\("),
        message=_msg(
            "manipulacion manual de sys.path",
            "rompe la instalacion y oculta imports",
            "harness de produccion",
            "declara el paquete y usa imports absolutos; el ajuste vive en scripts",
        ),
        skip_path_parts=NON_PRODUCTION,
    ),
    ReviewRule(
        id="RR004",
        symptom="TODO sin dueno ni issue",
        layer=EnforcementLayer.STATIC,
        pattern=re.compile(r"#\s*(?:TODO|FIXME)\b(?![^\n]*(?:#\d+|\([#\w@.-]+\)))"),
        message=_msg(
            "TODO sin trazabilidad",
            "un pendiente anonimo no se cierra nunca",
            "comentario TODO/FIXME",
            "anade `#123` o `(owner)` para que sea accionable",
        ),
    ),
    ReviewRule(
        id="RR005",
        symptom="mutable default argument",
        layer=EnforcementLayer.STATIC,
        pattern=re.compile(r"def\s+\w+\([^)]*=\s*(?:\[\]|\{\})"),
        message=_msg(
            "argumento por defecto mutable",
            "el estado se comparte entre llamadas",
            "firma de la funcion",
            "usa None y crea el contenedor dentro",
        ),
    ),
    ReviewRule(
        id="RR006",
        symptom="rationale en comentario, no en docstring/spec",
        layer=EnforcementLayer.STATIC,
        pattern=re.compile(r"(?m)(?:^[ \t]*#(?![!]).*\n){4,}"),
        message=_msg(
            f"bloque de mas de {MAX_COMMENT_BLOCK} lineas de comentario",
            "el rationale en comentarios envejece y crea precedente",
            "inicio del bloque",
            "mueve el porque a docstring/spec y deja el check que lo garantice",
        ),
    ),
)


def _applies(rule: ReviewRule, path: str) -> bool:
    """Indica si la regla aplica a una ruta.

    Args:
        rule: Regla a evaluar.
        path: Ruta posix.

    Returns:
        True si ningún ``skip_path_parts`` aparece en la ruta.
    """
    return not any(part in path for part in rule.skip_path_parts)


def scan_text(path: str, text: str, rules: Sequence[ReviewRule] = DEFAULT_RULES) -> list[Finding]:
    """Escanea un texto con las reglas (determinista, sin I/O).

    Args:
        path: Ruta usada en el hallazgo.
        text: Contenido a escanear.
        rules: Reglas a aplicar (DI/tests).

    Returns:
        Hallazgos ordenados por ruta, línea y regla.
    """
    normalized = path.replace("\\", "/")
    findings: list[Finding] = []
    for rule in rules:
        if not _applies(rule, normalized):
            continue
        for match in rule.pattern.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            findings.append(Finding(rule.id, normalized, line, rule.message))
    return sorted(findings, key=lambda item: (item.path, item.line, item.rule_id))


def _iter_python_files(roots: Iterable[Path]) -> Iterable[Path]:
    """Itera archivos Python bajo las raíces, podando directorios ignorados.

    Args:
        roots: Archivos o directorios.

    Yields:
        Rutas de archivos ``.py``.
    """
    for root in roots:
        if root.is_file():
            if root.suffix in SCAN_SUFFIXES:
                yield root
            continue
        for path in root.rglob("*.py"):
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            yield path


def scan_paths(roots: Iterable[Path | str], rules: Sequence[ReviewRule] = DEFAULT_RULES) -> list[Finding]:
    """Escanea archivos/directorios y devuelve los hallazgos.

    Args:
        roots: Rutas de archivos o directorios.
        rules: Reglas a aplicar.

    Returns:
        Hallazgos ordenados.
    """
    findings: list[Finding] = []
    for path in _iter_python_files(Path(root) for root in roots):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            logger.debug("review_rules: no se pudo leer %s: %s", path, exc)
            continue
        findings.extend(scan_text(path.as_posix(), text, rules))
    return sorted(findings, key=lambda item: (item.path, item.line, item.rule_id))


def render_findings(findings: Sequence[Finding]) -> str:
    """Renderiza los hallazgos como líneas ``path:line [ID] mensaje``.

    Args:
        findings: Hallazgos a renderizar.

    Returns:
        Texto (vacío si no hay hallazgos).
    """
    return "\n".join(f"{item.path}:{item.line} [{item.rule_id}] {item.message}" for item in findings)


__all__ = [
    "DEFAULT_RULES",
    "MAX_COMMENT_BLOCK",
    "EnforcementLayer",
    "Finding",
    "ReviewRule",
    "render_findings",
    "scan_paths",
    "scan_text",
]
