"""review_rules.py — CLI de correcciones recurrentes convertidas en checks.

Uso:
    python scripts/review_rules.py --paths harness scripts
    python scripts/review_rules.py --paths harness --json
    git diff | python scripts/review_rules.py --diff

Exit: 0 = limpio, 1 = hallazgos, 2 = uso/ruta inválida.

Spec: docs/specs/quality-pyramid.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from harness.quality.review_rules import (
    Finding,
    render_findings,
    scan_paths,
    scan_text,
)


def _added_lines(diff_text: str) -> dict[str, list[str]]:
    """Extrae las líneas añadidas de un diff unificado por archivo.

    Args:
        diff_text: Diff unificado.

    Returns:
        Mapa ruta -> líneas añadidas (sin el prefijo ``+``).
    """
    files: dict[str, list[str]] = {}
    current = "<diff>"
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            current = line[6:]
            files.setdefault(current, [])
        elif line.startswith("+") and not line.startswith("+++"):
            files.setdefault(current, []).append(line[1:])
    return files


def _scan_diff(diff_text: str) -> list[Finding]:
    """Escanea solo las líneas añadidas de un diff.

    Args:
        diff_text: Diff unificado.

    Returns:
        Hallazgos de las líneas nuevas.
    """
    findings: list[Finding] = []
    for path, lines in _added_lines(diff_text).items():
        findings.extend(scan_text(path, "\n".join(lines)))
    return sorted(findings, key=lambda item: (item.path, item.line, item.rule_id))


def main() -> int:
    """Punto de entrada de la CLI.

    Returns:
        0 sin hallazgos, 1 con hallazgos, 2 uso inválido.
    """
    parser = argparse.ArgumentParser(description="Checks de correcciones recurrentes (piramide de confianza)")
    parser.add_argument("--paths", nargs="+", default=[], help="Archivos o directorios")
    parser.add_argument("--diff", action="store_true", help="Leer diff unificado por stdin")
    parser.add_argument("--json", action="store_true", help="Salida JSON")
    args = parser.parse_args()

    if not args.paths and not args.diff:
        print("WHAT: falta --paths o --diff | WHY: no hay nada que escanear | WHERE: CLI")
        return 2

    if args.diff:
        findings = _scan_diff(sys.stdin.read())
    else:
        missing = [path for path in args.paths if not Path(path).exists()]
        if missing:
            print("WHAT: rutas inexistentes: " + ", ".join(missing) + " | WHY: no se puede escanear | WHERE: --paths")
            return 2
        findings = scan_paths(args.paths)

    if args.json:
        print(
            json.dumps(
                [
                    {
                        "rule_id": item.rule_id,
                        "path": item.path,
                        "line": item.line,
                        "message": item.message,
                    }
                    for item in findings
                ],
                indent=2,
                ensure_ascii=False,
            )
        )
    elif findings:
        print(render_findings(findings))
        print(f"\n{len(findings)} hallazgo(s). Cada uno indica WHAT/WHY/WHERE/FIX.")

    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
