"""check_docs_consistency.py — Gate de consistencia docs ↔ repo (SP-09).

Compara los conteos reales (agentes base y skills en `.opencode/`) con lo que
declara `README.md`, y bloquea claims legacy en `harness/README.md` (LanceDB,
21 agentes, 19 skills, Python 3.10).

Uso:
    python scripts/check_docs_consistency.py
    python scripts/check_docs_consistency.py --root . --json

Exit: 0 consistente, 1 drift, 2 archivos faltantes.

Spec: docs/specs/docs-ssot-drift.md.
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: Claims legacy prohibidos en harness/README.md.
LEGACY_TOKENS = ("LanceDB", "21 agentes", "19 skills", "Python 3.10")

#: Documentacion publica que no debe repetir conteos o claims obsoletos.
PUBLIC_DOCS = (
    "docs/README.md",
    "docs/src/es/README.md",
    "docs/src/en/README.md",
    "GUIA_SWARMIND.md",
    "SETUP.md",
    "docs/src/es/guide/agentes-y-skills.md",
    "AGENTS.md",
)

#: Claims obsoletos que delatan drift en la fachada publica.
STALE_PUBLIC_TOKENS = ("49 skills", "7.7k", "v4.1.0", "Python 3.10", "LanceDB")

#: Longitud máxima de harness/README.md.
MAX_HARNESS_README_LINES = 120


def _counts(root: Path) -> tuple[int, int]:
    """Cuenta agentes base y skills reales.

    Args:
        root: Raíz del repo.

    Returns:
        ``(agentes, skills)``.
    """
    agents_dir = root / ".opencode" / "agents"
    agents = [path for path in agents_dir.glob("*.md") if not path.name.endswith(".agent.min.md")]
    skills = [path for path in (root / ".opencode" / "skills").glob("*/SKILL.md") if path.is_file()]
    return len(agents), len(skills)


def _requires_python(root: Path) -> str:
    """Lee ``requires-python`` de pyproject.

    Args:
        root: Raíz del repo.

    Returns:
        Especificador o cadena vacía.
    """
    path = root / "pyproject.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    return str(data.get("project", {}).get("requires-python", ""))


def check(root: Path) -> list[str]:
    """Devuelve la lista de incidencias de consistencia.

    Args:
        root: Raíz del repo.

    Returns:
        Incidencias legibles (vacía si todo cuadra).
    """
    issues: list[str] = []
    agents, skills = _counts(root)
    readme_path = root / "README.md"
    harness_readme = root / "harness" / "README.md"
    if not readme_path.is_file():
        return [f"falta {readme_path}"]
    readme = readme_path.read_text(encoding="utf-8")
    if f"{agents} agents" not in readme:
        issues.append(f"README.md no declara '{agents} agents'")
    if f"{skills} skills" not in readme:
        issues.append(f"README.md no declara '{skills} skills'")
    requires = _requires_python(root)
    if "3.12" not in requires or "3.12" not in readme:
        issues.append("README.md/pyproject no declaran Python 3.12")
    if not harness_readme.is_file():
        issues.append(f"falta {harness_readme}")
        return issues
    harness_text = harness_readme.read_text(encoding="utf-8")
    issues.extend(
        f"harness/README.md contiene claim legacy: {token}" for token in LEGACY_TOKENS if token in harness_text
    )
    lines = len(harness_text.splitlines())
    if lines > MAX_HARNESS_README_LINES:
        issues.append(f"harness/README.md tiene {lines} lineas (> {MAX_HARNESS_README_LINES})")
    for rel in PUBLIC_DOCS:
        path = root / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        issues.extend(
            f"{rel} contiene claim legacy: {token}"
            for token in STALE_PUBLIC_TOKENS
            if token in text
        )
    return issues


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada de la CLI.

    Args:
        argv: Argumentos (None usa sys.argv).

    Returns:
        0 consistente, 1 drift, 2 archivos faltantes.
    """
    parser = argparse.ArgumentParser(description="Consistencia docs <-> repo")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print(f"WHAT: no existe {root} | WHY: no hay repo que auditar | WHERE: --root")
        return 2
    issues = check(root)
    if args.json:
        print(json.dumps({"ok": not issues, "issues": issues}, indent=2, ensure_ascii=False))
    elif issues:
        for issue in issues:
            print(f"- {issue}")
        print(f"docs-consistency: {len(issues)} incidencia(s)")
    else:
        print("docs-consistency: OK")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
