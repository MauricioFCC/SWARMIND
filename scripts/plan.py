"""plan.py — Enruta una tarea a un playbook y muestra el plan verificable.

Uso:
    python scripts/plan.py "reproduce el bug y arreglalo"
    python scripts/plan.py "la busqueda va lenta" --json
    python scripts/plan.py --principles

Exit: 0 = plan emitido, 2 = uso inválido.

Spec: docs/specs/quality-pyramid.md §9.
"""

from __future__ import annotations

import argparse
import json
import sys

from harness.quality.playbooks import render_plan, select_playbook
from harness.quality.principles import render_table


def main() -> int:
    """Punto de entrada de la CLI.

    Returns:
        0 si emite el plan o la tabla; 2 si falta la tarea.
    """
    parser = argparse.ArgumentParser(description="Router de playbooks (pstack adaptado)")
    parser.add_argument("task", nargs="?", default="", help="Tarea o goal")
    parser.add_argument("--json", action="store_true", help="Salida JSON")
    parser.add_argument("--principles", action="store_true", help="Tabla principio→código")
    args = parser.parse_args()

    if args.principles:
        print(render_table())
        return 0
    if not args.task.strip():
        print("WHAT: falta la tarea | WHY: no hay intencion que enrutar | WHERE: plan.py")
        return 2

    playbook = select_playbook(args.task)
    if args.json:
        print(
            json.dumps(
                {
                    "playbook": playbook.id,
                    "stage": playbook.stage,
                    "steps": list(playbook.steps),
                    "evidence": list(playbook.evidence),
                    "principles": list(playbook.principles),
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0
    print(render_plan(args.task, playbook))
    return 0


if __name__ == "__main__":
    sys.exit(main())
