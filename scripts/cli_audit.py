"""cli_audit.py — Audita CLIs para que los agentes puedan manejarlos.

Uso:
    python scripts/cli_audit.py --paths scripts
    python scripts/cli_audit.py --paths scripts --strict
    python scripts/cli_audit.py --paths scripts --json

Exit: 0 informativo (o sin hallazgos), 1 con `--strict` y hallazgos,
2 rutas inválidas.

Spec: docs/specs/cli-contract.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from harness.quality.cli_contract import audit_paths, render


def main() -> int:
    """Punto de entrada de la CLI.

    Returns:
        0 informativo, 1 strict con hallazgos, 2 rutas inválidas.
    """
    parser = argparse.ArgumentParser(description="Contrato de CLI para agentes")
    parser.add_argument("--paths", nargs="+", required=True, help="Archivos o directorios")
    parser.add_argument("--strict", action="store_true", help="Fallar si hay hallazgos")
    parser.add_argument("--json", action="store_true", help="Salida JSON")
    args = parser.parse_args()

    missing = [path for path in args.paths if not Path(path).exists()]
    if missing:
        print("WHAT: rutas inexistentes: " + ", ".join(missing) + " | WHY: no se puede auditar | WHERE: --paths")
        return 2

    issues = audit_paths(args.paths)
    if args.json:
        print(
            json.dumps(
                [
                    {
                        "rule": item.rule,
                        "severity": item.severity.value,
                        "path": item.path,
                        "detail": item.detail,
                    }
                    for item in issues
                ],
                indent=2,
                ensure_ascii=False,
            )
        )
    elif issues:
        print(render(issues))
        errors = sum(1 for item in issues if item.severity.value == "error")
        print(f"\n{len(issues)} hallazgo(s), {errors} ERROR.")
    else:
        print("cli_audit: sin hallazgos")

    return 1 if args.strict and issues else 0


if __name__ == "__main__":
    sys.exit(main())
