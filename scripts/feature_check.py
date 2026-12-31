"""feature_check.py — Ejecuta el mapa de features y guarda evidencia.

Uso:
    python scripts/feature_check.py
    python scripts/feature_check.py --feature docs-gate
    python scripts/feature_check.py --map docs/feature_map.json --out artifacts

Exit: 0 = todas las features ok, 1 = alguna falla, 2 = uso inválido.

Spec: docs/specs/quality-pyramid.md.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from harness.quality.feature_map import (
    default_feature_map,
    find_feature,
    load_feature_map,
    render_evidence,
    run_feature,
)


def main() -> int:
    """Punto de entrada de la CLI.

    Returns:
        0 si toda la evidencia pasa, 1 si alguna feature falla, 2 uso inválido.
    """
    parser = argparse.ArgumentParser(description="Evidencia de features (mapa ejecutable)")
    parser.add_argument("--map", default="", help="JSON del mapa (default: incorporado)")
    parser.add_argument("--feature", default="", help="Ejecutar solo esta feature")
    parser.add_argument("--out", default="", help="Directorio donde escribir evidence.md")
    args = parser.parse_args()

    if args.map:
        try:
            features = load_feature_map(args.map)
        except ValueError as exc:
            print(str(exc))
            return 2
    else:
        features = default_feature_map()

    if args.feature:
        selected = find_feature(features, args.feature)
        if selected is None:
            print(f"WHAT: feature desconocida {args.feature!r} | WHY: no esta en el mapa | WHERE: --feature")
            return 2
        features = (selected,)

    bundles = [run_feature(feature) for feature in features]
    markdown = render_evidence(bundles)
    if args.out:
        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "evidence.md").write_text(markdown, encoding="utf-8")
    else:
        print(markdown)

    failed = [bundle.feature_id for bundle in bundles if not bundle.ok]
    if failed:
        print(
            "WHAT: features fallidas: "
            + ", ".join(failed)
            + " | WHY: el comando no devolvio el exit esperado | WHERE: mapa"
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
