"""Detección AST de excepciones silenciosas (ERR: sin ``except`` mudo).

WHAT: clasifica handlers ``except`` cuyo cuerpo no diagnostica ni propaga el
error: solo ``pass``, ``continue``, ``break`` o ``return None`` (o ``return``
desnudo).

WHY: la regla ERR prohíbe silenciar errores y la regex histórica de
``phase1_bugs`` no ve AST ni ``return None``/``continue``. Investigación:
Pádua & Shang 2017 (anti-patrones frecuentes) y patrón ratchet con baseline.

WHERE: ``harness/quality/silent_except.py`` (lógica) y
``scripts/check_silent_except.py`` (CLI + gate).

Coste: O(archivos x nodos AST), memoria O(hallazgos); solo stdlib.
"""

from __future__ import annotations

import ast
import json
import logging
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

#: Tipos de handler silencioso (claves estables del baseline).
SILENT_KINDS: tuple[str, ...] = ("break", "continue", "pass", "return_none")

#: Directorios ignorados en el escaneo.
SKIP_DIRS: frozenset[str] = frozenset(
    {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache"}
)


@dataclass(frozen=True)
class SilentExceptFinding:
    """Un handler ``except`` silencioso localizado en el código.

    Attributes:
        path: Ruta POSIX relativa a la raíz escaneada.
        line: Línea del ``except`` (1-based).
        kind: Tipo de escape (``pass``, ``continue``, ``break`` o
            ``return_none``).
    """

    path: str
    line: int
    kind: str


def _escape_kind(stmt: ast.stmt) -> str | None:
    """Devuelve el tipo de escape silencioso de una sentencia, o ``None``.

    Args:
        stmt: Sentencia del cuerpo de un ``ExceptHandler``.

    Returns:
        ``pass``, ``continue``, ``break`` o ``return_none`` si la sentencia
        silencia el error; ``None`` en otro caso.
    """
    if isinstance(stmt, ast.Pass):
        return "pass"
    if isinstance(stmt, ast.Continue):
        return "continue"
    if isinstance(stmt, ast.Break):
        return "break"
    if isinstance(stmt, ast.Return):
        value = stmt.value
        if value is None or (
            isinstance(value, ast.Constant) and value.value is None
        ):
            return "return_none"
    return None


def _handler_kind(node: ast.ExceptHandler) -> str | None:
    """Clasifica un handler como silencioso según su cuerpo completo.

    Args:
        node: Nodo ``ExceptHandler`` del AST.

    Returns:
        Tipo silencioso si todas las sentencias son escapes silenciosos y hay
        al menos una; ``None`` si diagnostica, propaga o mezcla sentencias.
    """
    if not node.body:
        return None
    first = _escape_kind(node.body[0])
    if first is None:
        return None
    if all(_escape_kind(stmt) is not None for stmt in node.body[1:]):
        return first
    return None


def scan_source(source: str, path: str = "<string>") -> list[SilentExceptFinding]:
    """Escanea código fuente y devuelve sus handlers silenciosos.

    Args:
        source: Contenido del archivo Python.
        path: Etiqueta de ruta para los hallazgos.

    Returns:
        Hallazgos ordenados por línea. Si el archivo no parsea se registra un
        warning y se devuelve una lista vacía (otros gates reportan sintaxis).
    """
    try:
        tree = ast.parse(source, filename=path)
    except SyntaxError as exc:
        logger.warning("silent_except: %s no parsea (%s); omitido", path, exc.msg)
        return []
    findings = [
        SilentExceptFinding(path, node.lineno, kind)
        for node in ast.walk(tree)
        if isinstance(node, ast.ExceptHandler)
        and (kind := _handler_kind(node)) is not None
    ]
    return sorted(findings, key=lambda finding: (finding.line, finding.kind))


def _is_scannable(file: Path, root: Path, skip_tests: bool) -> bool:
    """Indica si un archivo ``.py`` entra en el escaneo.

    Args:
        file: Ruta candidata a escanear.
        root: Raíz del repo para calcular la ruta relativa.
        skip_tests: Si True excluye directorios llamados ``tests``.

    Returns:
        True si el archivo no vive en ``SKIP_DIRS`` ni en ``tests``.
    """
    if any(part in SKIP_DIRS for part in file.parts):
        return False
    return not (skip_tests and "tests" in file.relative_to(root).parts)


def iter_python_files(
    targets: Sequence[str | Path],
    *,
    root: Path,
    skip_tests: bool = True,
) -> list[Path]:
    """Lista archivos ``.py`` escaneables bajo ``targets``.

    Args:
        targets: Rutas a recorrer (archivo o directorio, relativas o absolutas).
        root: Raíz para resolver rutas relativas.
        skip_tests: Si True omite directorios ``tests`` y ``SKIP_DIRS``.

    Returns:
        Rutas ordenadas y sin duplicados.
    """
    files: set[Path] = set()
    for target in targets:
        path = Path(target) if Path(target).is_absolute() else root / target
        if path.is_file() and path.suffix == ".py":
            files.add(path)
        elif path.is_dir():
            files.update(
                file for file in path.rglob("*.py")
                if _is_scannable(file, root, skip_tests)
            )
    return sorted(files)


def scan_paths(
    targets: Sequence[str | Path] = ("harness", "scripts"),
    *,
    root: Path | None = None,
    skip_tests: bool = True,
) -> list[SilentExceptFinding]:
    """Escanea archivos ``.py`` y devuelve todos los handlers silenciosos.

    Args:
        targets: Rutas a escanear (por defecto ``harness`` y ``scripts``).
        root: Raíz del repo; ``None`` usa el directorio actual.
        skip_tests: Si True excluye directorios llamados ``tests``.

    Returns:
        Hallazgos con ruta POSIX relativa a ``root``.
    """
    base = Path.cwd() if root is None else root
    findings: list[SilentExceptFinding] = []
    for file in iter_python_files(targets, root=base, skip_tests=skip_tests):
        try:
            source = file.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as exc:
            logger.warning("silent_except: no se pudo leer %s (%s)", file, exc)
            continue
        findings.extend(scan_source(source, file.relative_to(base).as_posix()))
    return findings


def count_by_kind(findings: Iterable[SilentExceptFinding]) -> dict[str, int]:
    """Cuenta hallazgos por tipo con las claves de ``SILENT_KINDS``.

    Args:
        findings: Hallazgos del escáner.

    Returns:
        Mapa ``tipo -> conteo`` ordenado (incluye tipos con conteo 0).
    """
    counter = Counter(finding.kind for finding in findings)
    return {kind: counter.get(kind, 0) for kind in SILENT_KINDS}


def evaluate(counts: Mapping[str, int], baseline: Mapping[str, int]) -> list[str]:
    """Compara conteos contra el baseline; solo reporta incrementos.

    Args:
        counts: Conteos actuales por tipo.
        baseline: Conteos aceptados por tipo.

    Returns:
        Lista de fallos legibles (vacía si no hay regresiones).
    """
    failures: list[str] = []
    for kind, current in sorted(counts.items()):
        previous = baseline.get(kind, 0)
        if current > previous:
            failures.append(
                f"{kind}: {previous} -> {current} (+{current - previous})"
            )
    return failures


def load_baseline(path: Path) -> dict[str, int]:
    """Lee el baseline JSON de conteos (vacío si no existe o está corrupto).

    Args:
        path: Ruta del archivo JSON del baseline.

    Returns:
        Mapa ``tipo -> conteo``; ``{}`` si falta o no es JSON válido.
    """
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            logger.warning("silent_except: baseline %s no es un objeto", path)
            return {}
        return {str(key): int(value) for key, value in payload.items()}
    except (OSError, ValueError, TypeError) as exc:
        logger.warning("silent_except: baseline %s invalido (%s)", path, exc)
        return {}


def write_baseline(path: Path, counts: Mapping[str, int]) -> None:
    """Escribe el baseline JSON ordenado de forma determinista.

    Args:
        path: Ruta de salida del baseline.
        counts: Mapa ``tipo -> conteo`` a persistir.
    """
    path.write_text(
        json.dumps(dict(sorted(counts.items())), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
