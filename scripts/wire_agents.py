"""wire_agents.py — Inyecta el bloque de flujo SWARMIND en todos los agentes.

WHAT: toma el bloque de `.opencode/agents/_shared/flujo-swarmind.md` y lo
mantiene al final de cada agente base (`*.md`, sin `.agent.min.md`) entre
marcadores, de forma idempotente.

WHY: el flujo (plan.py → playbook, feature_check.py → evidencia, cita del
principio) debe llegar a todos los agentes, no solo a cinco; editar 26 archivos
a mano deriva. Un solo origen + codegen + `--check` evita el drift.

WHERE: `python scripts/wire_agents.py --check|--write`; el pre-commit puede
llamar a `--check`.

Exit: 0 = al día, 1 = drift (con `--check`), 2 = uso inválido.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / ".opencode" / "agents"
SHARED = AGENTS / "_shared" / "flujo-swarmind.md"
START = "<!-- flujo-swarmind:start -->"
END = "<!-- flujo-swarmind:end -->"


def _block() -> str:
    """Compone el bloque con marcadores desde la fuente compartida.

    Returns:
        Bloque listo para anexar.
    """
    body = SHARED.read_text(encoding="utf-8").strip()
    return f"{START}\n{body}\n{END}\n"


def _agents() -> list[Path]:
    """Agentes base (excluye minificados y subdirectorios).

    Returns:
        Rutas ordenadas.
    """
    return sorted(path for path in AGENTS.glob("*.md") if not path.name.endswith(".agent.min.md"))


def _wired(text: str, block: str) -> str:
    """Devuelve el texto con el bloque al final (reemplaza si existe).

    Args:
        text: Contenido actual del agente.
        block: Bloque con marcadores.

    Returns:
        Contenido con el bloque exacto al final.
    """
    if START in text and END in text:
        head = text.split(START, 1)[0].rstrip()
        return f"{head}\n\n{block}"
    legacy = re.search(r"^## Flujo (?:pstack|SWARMIND)\b", text, re.MULTILINE)
    if legacy:
        return f"{text[: legacy.start()].rstrip()}\n\n{block}"
    return f"{text.rstrip()}\n\n{block}"


def main() -> int:
    """Sincroniza (`--write`) o verifica (`--check`) los agentes.

    Returns:
        0 al día o escrito, 1 drift en `--check`, 2 uso inválido.
    """
    parser = argparse.ArgumentParser(description="Cablea agentes al flujo SWARMIND")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="Solo verificar")
    group.add_argument("--write", action="store_true", help="Aplicar el bloque")
    args = parser.parse_args()

    if not SHARED.is_file():
        print(f"WHAT: falta {SHARED} | WHY: no hay bloque que inyectar | WHERE: wire_agents")
        return 2

    block = _block()
    drifted: list[str] = []
    for path in _agents():
        current = path.read_text(encoding="utf-8")
        updated = _wired(current, block)
        if updated == current:
            continue
        drifted.append(path.name)
        if args.write:
            path.write_text(updated, encoding="utf-8")

    if args.write:
        print(f"wire_agents: {len(drifted)} agentes actualizados")
        return 0
    if drifted:
        print(
            f"WHAT: agentes sin el flujo al dia | WHY: drift de doctrina | WHERE: {', '.join(drifted)} | FIX: --write"
        )
        return 1
    print("wire_agents: todos los agentes al dia")
    return 0


if __name__ == "__main__":
    sys.exit(main())
