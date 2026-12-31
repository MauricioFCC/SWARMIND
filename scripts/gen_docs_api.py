"""gen_docs_api.py — Genera documentacion API Markdown desde docstrings con Griffe.

Usa **Griffe** (parsing AST, sin ejecutar el codigo) para extraer firma y
docstrings de modulos, clases y funciones de `harness/` y generar una
referencia API en Markdown, lista para commit y push.

Eficiencia (TKN): solo AST, cero ejecucion de codigo, cero LLM. La
referencia generada es 1:1 con el codigo fuente: si cambia la firma,
se regenera con un comando.

Uso:
    python scripts/gen_docs_api.py                          # paquete por defecto: harness
    python scripts/gen_docs_api.py --package memory_rag     # solo un paquete
    python scripts/gen_docs_api.py --output docs/src/es/api # salida custom
    python scripts/gen_docs_api.py --dry-run                # simula sin escribir
    python scripts/gen_docs_api.py --check                  # falla si hay drift

Exit: 0 = exito o sin drift; 1 = drift con --check; 2 = error de generacion.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import griffe

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constantes (MAG)
# ---------------------------------------------------------------------------
_HARNESS_ROOT = Path(__file__).resolve().parents[1] / "harness"
_DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "docs" / "src" / "es" / "api"
_DEFAULT_PACKAGE = "harness"
_HEADER = "<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->"
_ESCAPE_TABLE = str.maketrans({"_": r"\_", "*": r"\*", "|": r"\|"})
# Submodulos sin valor de API publica (tests, internos de build).
_SKIP_SUBMODULES = frozenset({"tests"})


def _escape(text: str) -> str:
    """Escapa caracteres Markdown reservados en texto plano.

    Args:
        text: Texto original.

    Returns:
        Texto con caracteres reservados escapados para Markdown.
    """
    return text.translate(_ESCAPE_TABLE)


def _docstring_summary(docstring: griffe.Docstring | None) -> str:
    """Extrae la primera linea (summary) de un docstring.

    Args:
        docstring: Docstring griffe o None.

    Returns:
        Primera linea no vacia del docstring, o "Sin docstring".
    """
    if docstring is None:
        return "_Sin docstring._"
    for line in docstring.value.splitlines():
        if line.strip():
            return _escape(line.strip())
    return "_Sin docstring._"


def _render_function(func: griffe.Function) -> str:
    """Renderiza una funcion o metodo como bloque Markdown.

    Args:
        func: Objeto griffe.Function.

    Returns:
        Bloque Markdown con firma y summary del docstring.
    """
    sig = _escape(func.signature()) or "()"
    lines = [
        f"### `{sig}`",
        "",
        _docstring_summary(func.docstring),
        "",
    ]
    if func.docstring is not None:
        for section in func.docstring.parsed:
            kind = section.kind.name.upper()
            if kind == "PARAMETERS":
                lines.append("**Parámetros:**")
                lines.append("")
                for item in getattr(section, "value", []):
                    lines.append(f"- `{_escape(str(item.name))}`: {_escape(str(item.description or ''))}")
                lines.append("")
            elif kind == "RETURNS":
                for item in getattr(section, "value", []):
                    lines.append(f"**Retorna:** {_escape(str(item.description or item.name or ''))}")
                    lines.append("")
            elif kind == "RAISES":
                lines.append("**Lanza:**")
                lines.append("")
                for item in getattr(section, "value", []):
                    lines.append(f"- `{_escape(str(item.annotation or item.name or ''))}`: {_escape(str(item.description or ''))}")
                lines.append("")
    return "\n".join(lines)


def _render_class(cls: griffe.Class) -> str:
    """Renderiza una clase como bloque Markdown con sus metodos.

    Args:
        cls: Objeto griffe.Class.

    Returns:
        Bloque Markdown de la clase y sus metodos publicos.
    """
    bases = f"({_escape(', '.join(str(b) for b in cls.bases))})" if cls.bases else ""
    lines = [
        f"## `{cls.name}{bases}`",
        "",
        _docstring_summary(cls.docstring),
        "",
    ]
    for member in cls.members.values():
        if isinstance(member, griffe.Function) and not member.name.startswith("_"):
            lines.append(_render_function(member))
    return "\n".join(lines)


def _render_module(module: griffe.Module, package_name: str) -> str:
    """Renderiza un modulo como seccion Markdown completa.

    Args:
        module: Objeto griffe.Module.
        package_name: Nombre del paquete al que pertenece.

    Returns:
        Seccion Markdown del modulo (con indice de submódulos si es paquete).
    """
    lines = [
        _HEADER,
        "",
        f"# API — `{package_name}`",
        "",
        _docstring_summary(module.docstring),
        "",
    ]
    submodules = [
        (name, member)
        for name, member in module.members.items()
        if isinstance(member, griffe.Module)
        and not name.startswith("_")
        and name not in _SKIP_SUBMODULES
    ]
    if submodules:
        lines.append("## Submódulos")
        lines.append("")
        for name, member in sorted(submodules):
            lines.append(f"- [`{package_name}.{name}`]({package_name}.{name}.md)")
        lines.append("")
    for member in module.members.values():
        if member.name.startswith("_"):
            continue
        if isinstance(member, griffe.Class):
            lines.append(_render_class(member))
        elif isinstance(member, griffe.Function):
            lines.append(_render_function(member))
    return "\n".join(lines)


def _is_public_module(name: str, member: object) -> bool:
    """Indica si un miembro de Griffe es un submodulo publico documentable."""
    return (
        isinstance(member, griffe.Module)
        and not name.startswith("_")
        and name not in _SKIP_SUBMODULES
    )


def _iter_submodules(
    module: griffe.Module, prefix: str
) -> list[tuple[str, griffe.Module]]:
    """Lista recursiva de submodulos publicos como ``(nombre, modulo)``."""
    found: list[tuple[str, griffe.Module]] = []
    for name, member in sorted(module.members.items()):
        if not _is_public_module(name, member):
            continue
        full_name = f"{prefix}.{name}"
        found.append((full_name, member))
        found.extend(_iter_submodules(member, full_name))
    return found


def _expected_docs(
    module: griffe.Module, full_name: str, output: Path
) -> dict[Path, str]:
    """Construye el contenido esperado de los .md generados (sin escribir)."""
    docs = {
        output / f"{name}.md": _render_module(sub, name)
        for name, sub in _iter_submodules(module, full_name)
    }
    index_name = "README.md" if full_name == "harness" else f"{full_name}.md"
    docs[output / index_name] = _render_module(module, full_name)
    return docs


def _stale_docs(output: Path, prefix: str, expected: set[Path]) -> list[Path]:
    """Lista .md generados por Griffe que ya no existen en el codigo actual."""
    stale: list[Path] = []
    for path in output.glob(f"{prefix}.*.md"):
        if not path.is_file() or path.resolve() in expected:
            continue
        try:
            head = path.read_text(encoding="utf-8", errors="replace")[: len(_HEADER)]
        except OSError as exc:
            logger.warning(
                "gen_docs_api | WHAT=lectura_fallo | WHY=%s | "
                "WHERE=_stale_docs | path=%s",
                exc,
                path,
            )
            continue
        if head == _HEADER:
            stale.append(path)
    return stale


def _cleanup_stale_docs(output: Path, prefix: str, expected: set[Path]) -> None:
    """Borra .md generados por Griffe que ya no existen en el codigo actual."""
    for path in _stale_docs(output, prefix, expected):
        path.unlink()


def _resolve_package(top: griffe.Module, package: str) -> griffe.Module:
    """Resuelve un paquete (``a``, ``a/b`` o ``a.b``) dentro del arbol Griffe."""
    mod = top
    for part in package.replace("\\", "/").replace(".", "/").split("/"):
        if not part:
            continue
        resolved = mod[part]
        if not isinstance(resolved, griffe.Module):
            raise FileNotFoundError(
                f"WHAT: '{package}' no es un modulo | WHY: es alias o archivo | "
                "WHERE: scripts/gen_docs_api.py -> _resolve_package()"
            )
        mod = resolved
    return mod


def _load_module(package: str) -> tuple[str, str, griffe.Module]:
    """Valida y carga el paquete Griffe indicado, con error legible."""
    normalized = package.replace("\\", "/").replace(".", "/")
    pkg_path = _HARNESS_ROOT if normalized == "harness" else _HARNESS_ROOT / normalized
    if not pkg_path.exists() or (normalized != "harness" and pkg_path.suffix):
        raise FileNotFoundError(
            f"WHAT: paquete '{package}' no existe en harness/"
            f"WHY: la ruta {pkg_path} no se encuentra"
            "WHERE: scripts/gen_docs_api.py -> _load_module()"
        )
    full_name = "harness" if normalized == "harness" else f"harness.{normalized.replace('/', '.')}"
    top = griffe.load(
        str(_HARNESS_ROOT),
        search_paths=[str(_HARNESS_ROOT.parent)],
        docstring_parser=griffe.Parser.auto,
    )
    mod = top if normalized == "harness" else _resolve_package(top, normalized)
    return normalized, full_name, mod


def generate(package: str, output: Path, *, dry_run: bool = False) -> Path:
    """Genera la referencia API recursiva del paquete en ``output``.

    Args:
        package: Paquete dentro de harness/ (``harness`` o ruta ``a/b``).
        output: Directorio donde se escriben los .md generados.
        dry_run: Si True, valida y calcula sin escribir ni borrar archivos.

    Returns:
        Ruta del archivo de indice generado.

    Raises:
        FileNotFoundError: Si el paquete no existe en harness/.
    """
    normalized, full_name, mod = _load_module(package)
    index = output / ("README.md" if normalized == "harness" else f"{full_name}.md")
    docs = _expected_docs(mod, full_name, output)
    expected = {path.resolve() for path in docs}
    stale = _stale_docs(output, full_name, expected)
    if dry_run:
        return index
    output.mkdir(parents=True, exist_ok=True)
    for path, text in docs.items():
        path.write_text(text, encoding="utf-8")
    for path in stale:
        path.unlink()
    return index


def check_docs(package: str, output: Path) -> list[str]:
    """Compara los docs generados en disco con el codigo actual (sin escribir).

    Args:
        package: Paquete dentro de harness/ (``harness`` o ruta ``a/b``).
        output: Directorio con los .md generados a comparar.

    Returns:
        Lista de incidencias (falta/desactualizado/obsoleto); vacia si no hay drift.
    """
    _normalized, full_name, mod = _load_module(package)
    docs = _expected_docs(mod, full_name, output)
    expected = {path.resolve() for path in docs}
    issues: list[str] = []
    for path, text in docs.items():
        if not path.is_file():
            issues.append(f"falta {path.name}")
        elif path.read_text(encoding="utf-8", errors="replace") != text:
            issues.append(f"desactualizado {path.name}")
    issues.extend(
        f"obsoleto {stale.name}"
        for stale in _stale_docs(output, full_name, expected)
    )
    return issues


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI: genera o verifica la referencia API y reporta.

    Args:
        argv: Argumentos CLI (None usa sys.argv).

    Returns:
        0 OK, 1 drift con --check, 2 error de generacion/paquete ausente.
    """
    parser = argparse.ArgumentParser(description="Genera API docs con Griffe")
    parser.add_argument("--package", default=_DEFAULT_PACKAGE, help="Paquete a documentar")
    parser.add_argument("--output", type=Path, default=_DEFAULT_OUTPUT, help="Directorio de salida")
    parser.add_argument("--dry-run", action="store_true", help="Simula sin escribir archivos")
    parser.add_argument("--check", action="store_true", help="Compara sin escribir; exit 1 si hay drift")
    args = parser.parse_args(argv)
    if args.check:
        try:
            issues = check_docs(args.package, args.output)
        except FileNotFoundError as error:
            print(f"ERROR: {error}", file=sys.stderr)
            return 2
        if issues:
            for issue in issues:
                print(f"DRIFT: {issue}")
            print(f"API docs: {len(issues)} hallazgo(s) de drift")
            return 1
        print("API docs: sin drift")
        return 0
    try:
        index = generate(args.package, args.output, dry_run=args.dry_run)
    except FileNotFoundError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    if args.dry_run:
        print(f"DRY-RUN: referencia API se generaria en {index}")
        return 0
    print(f"OK: referencia API generada en {index}")
    return 0


if __name__ == "__main__":
    sys.exit(main())