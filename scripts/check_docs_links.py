"""Gate de enlaces internos y externos de la documentación.

Resuelve enlaces Markdown relativos y rutas raíz de mdbook (`/assets/x` →
`docs/src/<lang>/assets/x`) y falla si el destino no existe. Con `--external`
valida también URLs http(s) con timeout y concurrencia (red: usar en CI
programado, no en pre-commit).

Uso:
    python scripts/check_docs_links.py
    python scripts/check_docs_links.py README.md docs/README.md
    python scripts/check_docs_links.py --external --external-timeout 10

Exit: 0 = sin enlaces rotos; 1 = enlaces rotos o externos fallidos; 2 = uso.
"""

from __future__ import annotations

import argparse
import re
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
_LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)")
_SKIP_PREFIXES = ("http://", "https://", "mailto:", "tel:", "#")
DEFAULT_FILES = (
    "README.md",
    "GUIA_SWARMIND.md",
    "SETUP.md",
    "docs/README.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "harness/README.md",
    ".opencode/README.md",
)

#: Directorios de documentacion publica cubiertos por el gate de enlaces.
DEFAULT_DIRS = (
    "docs/src",
    "docs/knowledge",
    "docs/skills",
    "docs/fdd",
    "docs/specs",
    "docs/research",
)


@dataclass(frozen=True)
class BrokenLink:
    """Enlace relativo cuyo destino no existe."""

    source: Path
    line: int
    target: str
    resolved: Path


@dataclass(frozen=True)
class ExternalIssue:
    """URL externa que no respondio con un estado valido.

    Attributes:
        url: URL externa revisada.
        source: Archivo que la referencia.
        reason: Causa legible del fallo.
        blocking: True si es un fallo definitivo (p. ej. 404); False si es
            transitorio/bloqueo anti-bot (timeout, 403, 429, 5xx).
    """

    url: str
    source: Path
    reason: str
    blocking: bool = True


#: Funcion que devuelve el codigo HTTP de una URL (inyectable en tests).
ExternalFetcher = Callable[[str, float], int]

#: Estados 4xx que suelen deberse a bloqueo/limite y no a enlace roto.
_TRANSIENT_4XX = frozenset({401, 403, 408, 425, 429, 451})


def iter_links(path: Path) -> list[tuple[int, str]]:
    """Lista (línea, destino) de enlaces Markdown fuera de bloques de código."""
    links: list[tuple[int, str]] = []
    in_fence = False
    for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        links.extend((number, target) for target in _LINK.findall(line))
    return links


def _base_dir(path: Path) -> Path:
    """Directorio base para resolver rutas mdbook (``/x``) o relativas."""
    parts = path.resolve().parts
    if "docs" in parts and "src" in parts:
        index = parts.index("src")
        if index + 1 < len(parts):
            return Path(*parts[: index + 2])
    return path.parent


def resolve(path: Path, target: str) -> Path:
    """Resuelve un destino interno (relativo o raíz mdbook) a ruta absoluta."""
    clean = unquote(target.split("#", 1)[0].split("?", 1)[0])
    if clean.startswith("/"):
        return (_base_dir(path) / clean.lstrip("/")).resolve()
    return (path.parent / clean).resolve()


def check_files(paths: list[Path]) -> list[BrokenLink]:
    """Devuelve los enlaces internos rotos de ``paths`` existentes."""
    broken: list[BrokenLink] = []
    for path in paths:
        if not path.is_file():
            continue
        broken.extend(
            BrokenLink(path, line, target, resolve(path, target))
            for line, target in iter_links(path)
            if not target.startswith(_SKIP_PREFIXES)
            and not target.startswith(("{{", "<"))
            and not resolve(path, target).exists()
        )
    return broken


def default_paths() -> list[Path]:
    """Ficheros publicos (raiz y docs) que el gate valida por defecto."""
    paths = [ROOT / name for name in DEFAULT_FILES]
    for directory in DEFAULT_DIRS:
        paths.extend(sorted((ROOT / directory).rglob("*.md")))
    return paths


def extract_external_urls(paths: Iterable[Path]) -> dict[str, Path]:
    """Mapea URL externa normalizada -> primer archivo que la referencia."""
    urls: dict[str, Path] = {}
    for path in paths:
        if not path.is_file():
            continue
        for _line, target in iter_links(path):
            if not target.startswith(("http://", "https://")):
                continue
            clean = target.split("#", 1)[0]
            if clean and clean not in urls:
                urls[clean] = path
    return urls


def _http_status(url: str, method: str, timeout: float) -> int:
    """Ejecuta una peticion HTTP y devuelve su codigo de estado."""
    request = urllib.request.Request(
        url,
        method=method,
        headers={"User-Agent": "SwarmindDocsLinkChecker/1.0"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return int(response.status)


def fetch_external_status(url: str, timeout: float = 10.0) -> int:
    """Obtiene el estado HTTP con HEAD y fallback GET para 403/405/501."""
    try:
        return _http_status(url, "HEAD", timeout)
    except urllib.error.HTTPError as exc:
        if exc.code not in (403, 405, 501):
            return int(exc.code)
    return _http_status(url, "GET", timeout)


def _check_one_external(
    url: str, source: Path, fetcher: ExternalFetcher, timeout: float
) -> ExternalIssue | None:
    """Valida una URL; devuelve ``ExternalIssue`` si falla."""
    try:
        status = int(fetcher(url, timeout))
    except Exception as exc:  # noqa: BLE001
        return ExternalIssue(url, source, f"error: {exc}"[:160], blocking=False)
    if 200 <= status < 400:
        return None
    blocking = 400 <= status < 500 and status not in _TRANSIENT_4XX
    return ExternalIssue(url, source, f"HTTP {status}", blocking=blocking)


def check_external_links(
    paths: Iterable[Path],
    *,
    fetcher: ExternalFetcher = fetch_external_status,
    timeout: float = 10.0,
    workers: int = 8,
) -> tuple[int, list[ExternalIssue]]:
    """Revisa URLs externas de ``paths`` en paralelo; devuelve (total, fallos)."""
    urls = extract_external_urls(paths)
    if not urls:
        return 0, []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {
            url: pool.submit(_check_one_external, url, source, fetcher, timeout)
            for url, source in urls.items()
        }
        issues = [
            issue
            for future in futures.values()
            if (issue := future.result()) is not None
        ]
    return len(urls), issues


def main(
    argv: list[str] | None = None,
    *,
    fetcher: ExternalFetcher | None = None,
) -> int:
    """CLI: exit 1 si hay enlaces internos o (con --external) externos rotos."""
    parser = argparse.ArgumentParser(description="Verifica enlaces de docs")
    parser.add_argument("paths", nargs="*", help="Markdown a revisar (default: publicos)")
    parser.add_argument(
        "--external", action="store_true",
        help="valida tambien URLs http(s) (red; usar en CI programado)",
    )
    parser.add_argument(
        "--external-timeout", type=float, default=10.0,
        help="timeout por URL externa en segundos (default: 10)",
    )
    parser.add_argument(
        "--external-workers", type=int, default=8,
        help="peticiones externas en paralelo (default: 8)",
    )
    args = parser.parse_args(argv)
    paths = [Path(item) for item in args.paths] if args.paths else default_paths()
    broken = check_files(paths)
    for item in broken:
        try:
            shown = item.resolved.relative_to(ROOT)
        except ValueError:
            shown = item.resolved
        print(f"{item.source.relative_to(ROOT)}:{item.line}: {item.target} -> {shown}")
    print(f"enlaces rotos: {len(broken)} en {len(paths)} archivo(s)")
    external_issues: list[ExternalIssue] = []
    if args.external:
        checked, external_issues = check_external_links(
            paths,
            fetcher=fetcher or fetch_external_status,
            timeout=args.external_timeout,
            workers=args.external_workers,
        )
        blocking = [item for item in external_issues if item.blocking]
        unverified = [item for item in external_issues if not item.blocking]
        for issue in external_issues:
            kind = "ROTO" if issue.blocking else "NO-VERIFICABLE"
            print(f"EXTERNO {kind}: {issue.source}: {issue.url} ({issue.reason})")
        print(
            f"externos: {checked} revisados, {len(blocking)} fallidos, "
            f"{len(unverified)} no verificables"
        )
        return 1 if broken or blocking else 0
    return 1 if broken else 0


if __name__ == "__main__":
    raise SystemExit(main())
