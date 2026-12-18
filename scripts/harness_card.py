"""harness_card.py — Genera o verifica el HARNESS.json de un run.

Uso:
    python scripts/harness_card.py --model opencode-go/deepseek --out HARNESS.json
    python scripts/harness_card.py --verify HARNESS.json

Exit: 0 ok, 1 tarjeta inválida, 2 uso/archivo inválido.

Spec: docs/specs/harness-card.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from harness.observability.harness_card import build_card, verify_card


def main() -> int:
    """Punto de entrada de la CLI.

    Returns:
        0 ok, 1 inválida, 2 uso/archivo inválido.
    """
    parser = argparse.ArgumentParser(description="Harness Card (HARNESS.json)")
    parser.add_argument("--model", default="unspecified", help="Modelo del run")
    parser.add_argument("--out", default="", help="Escribir la tarjeta aquí")
    parser.add_argument("--verify", default="", help="Verificar un HARNESS.json")
    parser.add_argument("--json", action="store_true", help="Imprimir JSON por stdout")
    parser.add_argument("--context-window", type=int, default=0)
    parser.add_argument("--max-output", type=int, default=0)
    args = parser.parse_args()

    if args.verify:
        path = Path(args.verify)
        if not path.is_file():
            print(f"WHAT: no existe {path} | WHY: no hay tarjeta | WHERE: --verify")
            return 2
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            print(f"WHAT: JSON invalido | WHY: {exc} | WHERE: --verify")
            return 1
        errors = verify_card(data)
        if errors:
            print("Tarjeta invalida: " + "; ".join(errors))
            return 1
        print("HARNESS.json valido")
        return 0

    limits: dict[str, int] = {}
    if args.context_window:
        limits["context_window"] = args.context_window
    if args.max_output:
        limits["max_output"] = args.max_output
    card = build_card(args.model, limits=limits)
    text = json.dumps(card.to_dict(), indent=2, ensure_ascii=False)
    if args.out:
        path = Path(args.out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"HARNESS.json escrito en {path} (card_id={card.card_id[:12]})")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
