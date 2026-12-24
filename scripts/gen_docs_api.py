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

Exit codes: 0 = exito, 1 = error de entrada, 2 = error de generacion.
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
            if section.kind.name == "PARAMETERS":
                lines.append("**Parámetros:**")
                lines.append("")
                for item in getattr(section, "value", []):
                    lines.append(f"- `{_escape(str(item.name))}`: {_escape(str(item.description or ''))}")
                lines.append("")
            elif section.kind.name == "RETURNS":
                for item in getattr(section, "value", []):
                    lines.append(f"**Retorna:** {_escape(str(item.description or item.name or ''))}")
                    lines.append("")
            elif section.kind.name == "RAISES":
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


def _write_submodule_docs(
    output: Path, modules: list[tuple[str, griffe.Module]]
) -> set[Path]:
    """Escribe un .md por submodulo y devuelve las rutas resueltas escritas."""
    written: set[Path] = set()
    for full_name, module in modules:
        path = output / f"{full_name}.md"
        path.write_text(_render_module(module, full_name), encoding="utf-8")
        written.add(path.resolve())
    return written


def _cleanup_stale_docs(output: Path, prefix: str, expected: set[Path]) -> None:
    """Borra .md generados por Griffe que ya no existen en el codigo actual."""
    for path in output.glob(f"{prefix}.*.md"):
        if not path.is_file() or path.resolve() in expected:
            continue
        try:
            head = path.read_text(encoding="utf-8", errors="replace")[: len(_HEADER)]
        except OSError as exc:
            logger.warning(
                "gen_docs_api | WHAT=lectura_fallo | WHY=%s | "
                "WHERE=_cleanup_stale_docs | path=%s",
                exc,
                path,
            )
            continue
        if head == _HEADER:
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
                "WHERE: scripts/gen_docs_api.py -> generate()"
            )
        mod = resolved
    return mod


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
    normalized = package.replace("\\", "/").replace(".", "/")
    pkg_path = _HARNESS_ROOT if normalized == "harness" else _HARNESS_ROOT / normalized
    if not pkg_path.exists() or (normalized != "harness" and pkg_path.suffix):
        raise FileNotFoundError(
            f"WHAT: paquete '{package}' no existe en harness/"
            f"WHY: la ruta {pkg_path} no se encuentra"
            "WHERE: scripts/gen_docs_api.py -> generate()"
        )
    full_name = "harness" if normalized == "harness" else f"harness.{normalized.replace('/', '.')}"
    index = output / ("README.md" if normalized == "harness" else f"{full_name}.md")
    if dry_run:
        return index
    output.mkdir(parents=True, exist_ok=True)
    top = griffe.load(str(_HARNESS_ROOT), search_paths=[str(_HARNESS_ROOT.parent)])
    mod = top if normalized == "harness" else _resolve_package(top, normalized)
    modules = _iter_submodules(mod, full_name)
    written = _write_submodule_docs(output, modules)
    index.write_text(_render_module(mod, full_name), encoding="utf-8")
    written.add(index.resolve())
    _cleanup_stale_docs(output, full_name, written)
    return index


def main() -> int:
    """Punto de entrada CLI: genera la referencia API y reporta el resultado.

    Returns:
        0 si todo es correcto; 2 si la generacion falla.
    """
    parser = argparse.ArgumentParser(description="Genera API docs con Griffe")
    parser.add_argument("--package", default=_DEFAULT_PACKAGE, help="Paquete a documentar")
    parser.add_argument("--output", type=Path, default=_DEFAULT_OUTPUT, help="Directorio de salida")
    parser.add_argument("--dry-run", action="store_true", help="Simula sin escribir archivos")
    args = parser.parse_args()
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