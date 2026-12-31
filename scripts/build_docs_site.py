"""build_docs_site.py - Construye el sitio HTML de docs con mdBook (ES y EN).

Genera un libro mdBook por idioma (espanol primario y resumen en ingles) en
`docs/book/es` y `docs/book/en`, y un `index.html` de entrada que enlaza ambos.
No modifica `book.toml`: crea una configuracion temporal con rutas relativas.

Uso:
    python scripts/build_docs_site.py
    python scripts/build_docs_site.py --lang es --dest docs/book
    python scripts/build_docs_site.py --dry-run --json
    python scripts/build_docs_site.py --mdbook-bin /ruta/mdbook

Exit: 0 = sitio generado; 1 = fallo de build; 2 = error de entorno/argumentos.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANG_DIRS: dict[str, str] = {"es": "docs/src/es", "en": "docs/src/en"}
SiteRunner = Callable[[list[str], Path], int]


def render_book_toml(base_text: str, language: str) -> str:
    """Adapta ``book.toml`` a un idioma con rutas relativas al temporal.

    Args:
        base_text: Contenido del ``book.toml`` raiz.
        language: ``es`` o ``en``.

    Returns:
        Texto de configuracion con ``language``, ``src`` y ``theme`` ajustados.

    Raises:
        ValueError: Si el idioma no esta soportado.
    """
    if language not in LANG_DIRS:
        raise ValueError(
            f"WHAT: idioma '{language}' no soportado | "
            f"WHY: solo {sorted(LANG_DIRS)} | WHERE: render_book_toml()"
        )
    text = re.sub(
        r'(?m)^language\s*=.*$', f'language = "{language}"', base_text
    )
    text = re.sub(
        r'(?m)^src\s*=.*$', f'src = "../{LANG_DIRS[language]}"', text
    )
    text = text.replace('theme = "docs/theme"', 'theme = "../docs/theme"')
    text = text.replace(
        'additional-css = ["docs/theme/custom.css"]',
        'additional-css = ["../docs/theme/custom.css"]',
    )
    return text


def _default_runner(command: list[str], cwd: Path) -> int:
    """Ejecuta mdbook en subproceso y devuelve su exit code."""
    completed = subprocess.run(command, cwd=cwd, check=False)
    return int(completed.returncode)


def _write_landing(dest: Path, languages: Sequence[str]) -> Path:
    """Escribe ``index.html`` de entrada con enlaces a cada idioma."""
    dest.mkdir(parents=True, exist_ok=True)
    links = "\n".join(
        f'    <li><a href="{lang}/index.html">{lang.upper()}</a></li>'
        for lang in languages
    )
    html = (
        "<!doctype html>\n<html lang=\"es\">\n<head>\n"
        "  <meta charset=\"utf-8\">\n"
        "  <title>Swarmind Harness Manual</title>\n"
        "</head>\n<body>\n  <h1>Swarmind Harness Manual</h1>\n"
        f"  <ul>\n{links}\n  </ul>\n</body>\n</html>\n"
    )
    path = dest / "index.html"
    path.write_text(html, encoding="utf-8")
    return path


def build_site(
    root: Path,
    dest: Path,
    *,
    languages: Sequence[str] = ("es", "en"),
    mdbook_bin: str | None = None,
    runner: SiteRunner | None = None,
    dry_run: bool = False,
) -> dict[str, object]:
    """Construye el sitio mdBook de los idiomas indicados.

    Args:
        root: Raiz del repo con ``book.toml`` y ``docs/``.
        dest: Directorio de salida (p. ej. ``docs/book``).
        languages: Idiomas a construir (subconjunto de ``es``/``en``).
        mdbook_bin: Ruta o nombre del binario mdbook (default: PATH).
        runner: Ejecutor inyectable ``(command, cwd) -> exit_code``.
        dry_run: Si True, no escribe ni ejecuta mdBook.

    Returns:
        Diccionario con ``dry_run``, ``dest``, ``languages``, ``commands`` y
        ``landing`` (cuando se construyo).

    Raises:
        FileNotFoundError: Si no se encuentra mdbook (fuera de dry-run).
        RuntimeError: Si mdbook devuelve un exit code distinto de 0.
    """
    selected = [lang for lang in languages if lang in LANG_DIRS]
    if not selected:
        raise ValueError("WHAT: sin idiomas validos | WHY: usar es/en | WHERE: build_site()")
    target = dest if dest.is_absolute() else root / dest
    if dry_run:
        return {
            "dry_run": True,
            "dest": str(target),
            "languages": selected,
            "commands": [],
        }
    mdbook = mdbook_bin or shutil.which("mdbook")
    if mdbook is None:
        raise FileNotFoundError(
            "WHAT: mdbook no instalado | WHY: falta binario para construir HTML | "
            "WHERE: scripts/build_docs_site.py -> build_site()"
        )
    base_text = (root / "book.toml").read_text(encoding="utf-8")
    execute = runner or _default_runner
    commands: list[list[str]] = []
    built: list[str] = []
    with tempfile.TemporaryDirectory(prefix=".docs-build-", dir=root) as raw:
        temp_root = Path(raw)
        for language in selected:
            (temp_root / "book.toml").write_text(
                render_book_toml(base_text, language), encoding="utf-8"
            )
            lang_dest = target / language
            command = [
                str(mdbook), "build", "--dest-dir", str(lang_dest), str(temp_root)
            ]
            commands.append(command)
            code = execute(command, root)
            if code != 0:
                raise RuntimeError(
                    f"WHAT: mdbook build fallo | WHY=exit {code} | "
                    f"WHERE: build_docs_site.py lang={language}"
                )
            built.append(language)
    landing = _write_landing(target, selected)
    return {
        "dry_run": False,
        "dest": str(target),
        "languages": selected,
        "commands": commands,
        "built": built,
        "landing": str(landing),
    }


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI del generador del sitio mdBook.

    Args:
        argv: Argumentos CLI (None usa sys.argv).

    Returns:
        0 si el sitio se construyo; 2 ante error de entorno o argumentos.
    """
    parser = argparse.ArgumentParser(description="Construye el sitio HTML mdBook")
    parser.add_argument("--root", type=Path, default=ROOT, help="Raiz del repo")
    parser.add_argument("--dest", type=Path, default=None, help="Directorio de salida")
    parser.add_argument(
        "--lang", choices=("all", "es", "en"), default="all", help="Idioma del libro"
    )
    parser.add_argument("--mdbook-bin", default=None, help="Binario mdbook")
    parser.add_argument("--dry-run", action="store_true", help="Simula sin escribir")
    parser.add_argument("--json", action="store_true", help="Salida JSON")
    args = parser.parse_args(argv)
    languages = ("es", "en") if args.lang == "all" else (args.lang,)
    dest = args.dest or args.root / "docs" / "book"
    try:
        result = build_site(
            args.root, dest, languages=languages,
            mdbook_bin=args.mdbook_bin, dry_run=args.dry_run,
        )
    except (FileNotFoundError, RuntimeError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        prefix = "DRY-RUN" if result["dry_run"] else "OK"
        print(f"{prefix}: sitio mdBook en {result['dest']} ({result['languages']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
