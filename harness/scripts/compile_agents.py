#!/usr/bin/env python3
"""
compile_agents.py — Pre-compila agent prompts .md a version minimal (.agent.min.md).

Lee agent profiles de `.opencode/agents/{role}.md` y genera
`.opencode/agents/{role}.agent.min.md` con:
  - Frontmatter COMPLETO (el discovery en agent_discovery/parsing.py depende
    de triggers/capabilities/aliases/description; no se puede reducir).
  - Headings (#, ##, ###, ####), checklists, tablas y guardrails (✅, ⚠️, ❌).
  - Listas, reglas numeradas y bloques de config (variable = valor).
  - Referencias a archivos de config/politica (`*.yaml|yml|json|toml`), p. ej.
    `coordinator_policy.yaml` (SSOT de politica del coordinator, ADR-0103).

Omite:
  - Mermaid diagrams (```mermaid ... ```)
  - Ejemplos largos (>3 lineas de codigo)
  - Parrafos de prosa sin estructura

Nota: el frontmatter del ``.agent.min.md`` se marca con ``hidden: true`` para
que OpenCode NO liste la variante minificada como agente propio (deriva el ID
del nombre de archivo: ``<role>.agent.min.md`` -> ``<role>.agent.min``). El
harness sigue leyendo este archivo como prompt pre-compilado del ``.md``.

Modo de uso:
    python harness/scripts/compile_agents.py
    python harness/scripts/compile_agents.py --role quality-gate  # solo uno
    python harness/scripts/compile_agents.py --dry-run  # mostrar que se compilaria sin escribir

Ahorro estimado: 40-60% de tokens en carga de agent profiles.
"""

from __future__ import annotations

import argparse
import logging
import re
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

# Raiz del proyecto
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent  # Swarmind/
AGENTS_DIR = PROJECT_ROOT / ".opencode" / "agents"

#: Referencias a archivos de config/politica que SIEMPRE se preservan. El
#: coordinator apunta a `coordinator_policy.yaml` (SSOT de politica, ADR-0103);
#: sin esta regla la prosa que lo referencia se descartaria al minificar.
CONFIG_REF_PATTERN = re.compile(
    r"[\w./\\-]+\.(?:ya?ml|json|toml|ini|cfg)", re.IGNORECASE
)

# Secciones que siempre preservar
KEEP_SECTIONS: set[str] = {
    "mision", "mission",
    "flujo", "flow",
    "reglas", "rules",
    "formato", "format",
    "output",
    "gates",
    "estrategia", "strategy",
    "capacidades", "capabilities",
    "comandos", "commands",
}


def find_agent_files(base: Path = AGENTS_DIR) -> list[Path]:
    """Encontrar todos los archivos .md de agentes (excluyendo .agent.min.md)."""
    if not base.exists():
        logger.warning("Agents directory not found: %s", base)
        return []
    return sorted(
        f for f in base.glob("*.md") if not f.name.endswith(".agent.min.md")
    )


class _AgentMinifyState:
    """Estado mutable de la minificacion de un prompt de agente."""

    def __init__(self) -> None:
        """Inicializa contadores y banderas del parser de lineas."""
        self.minified: list[str] = []
        self.in_frontmatter = False
        self.frontmatter_ended = False
        self.in_mermaid = False
        self.in_code_block = False
        self.code_block_lines = 0
        self.skip_verbose_paragraph = False
        self.verbose_line_count = 0


def _is_agent_structural_line(stripped: str) -> bool:
    """Indica si una linea estructurada de agente debe preservarse siempre."""
    return any((
        stripped.startswith("#"),
        stripped.startswith(("- [", "* [")),
        stripped.startswith("|"),
        any(stripped.startswith(g) for g in ("✅", "⚠️", "❌", "🔴", "🟢", "📌")),
        "@" in stripped and not stripped.startswith("```"),
        stripped.startswith("!"),
        stripped.startswith(("- ", "* ")),
        bool(CONFIG_REF_PATTERN.search(stripped)),
    ))


def _is_agent_verbose_line(stripped: str) -> bool:
    """Detecta parrafos verbosos largos sin estructura markdown."""
    return len(stripped) > 120 and not any(
        c in stripped for c in (":", "|", "-", "#")
    )


def _handle_agent_blocks(
    line: str, stripped: str, state: _AgentMinifyState
) -> bool:
    """Procesa bloques mermaid y de codigo; retorna True si consumio la linea."""
    if stripped == "```mermaid":
        state.in_mermaid = True
        return True
    if state.in_mermaid:
        if stripped == "```":
            state.in_mermaid = False
        return True
    if stripped.startswith("```"):
        if state.in_code_block:
            state.in_code_block = False
            state.code_block_lines = 0
        else:
            state.in_code_block = True
            state.code_block_lines = 0
        state.minified.append(line)
        return True
    if state.in_code_block:
        state.code_block_lines += 1
        if state.code_block_lines <= 5:
            state.minified.append(line)
        return True
    return False


def _handle_agent_frontmatter(
    line: str, stripped: str, state: _AgentMinifyState
) -> bool:
    """Procesa frontmatter preservando todo su contenido y anadiendo hidden."""
    if stripped == "---" and not state.frontmatter_ended:
        if not state.in_frontmatter:
            state.in_frontmatter = True
            state.minified.append("---")
            state.minified.append("hidden: true")
        else:
            state.in_frontmatter = False
            state.frontmatter_ended = True
            state.minified.append("---")
        return True
    if state.in_frontmatter:
        state.minified.append(line)
        return True
    return False


def _process_agent_line(
    line: str, stripped: str, state: _AgentMinifyState
) -> None:
    """Procesa una linea normal aplicando reglas de preservacion del prompt."""
    if stripped == "":
        state.skip_verbose_paragraph = False
        state.verbose_line_count = 0
    if _is_agent_structural_line(stripped):
        state.minified.append(line)
        state.verbose_line_count = 0
        state.skip_verbose_paragraph = False
        return
    if stripped == "" and state.minified and state.minified[-1].strip():
        state.minified.append(line)
        return
    if _is_agent_verbose_line(stripped):
        state.verbose_line_count += 1
        if state.verbose_line_count >= 3:
            state.skip_verbose_paragraph = True
        if state.skip_verbose_paragraph:
            return
    if "=" in stripped and len(stripped) < 100:
        state.minified.append(line)
        return
    if re.match(r"^\d+\.", stripped) and len(stripped) < 200:
        state.minified.append(line)


def _dedupe_blank_lines(lines: list[str]) -> list[str]:
    """Elimina lineas en blanco consecutivas dejando solo una."""
    result: list[str] = []
    prev_blank = False
    for line in lines:
        is_blank = line.strip() == ""
        if is_blank and prev_blank:
            continue
        result.append(line)
        prev_blank = is_blank
    return result


def minify_agent(md_content: str) -> str:
    """Compila agent prompt a version minima para contexto.

    Preserva frontmatter, headings, checklists, tablas, guardrails y
    referencias de config; omite mermaid, ejemplos extensos y prosa larga.
    """
    state = _AgentMinifyState()
    for line in md_content.split("\n"):
        stripped = line.strip()
        if _handle_agent_blocks(line, stripped, state):
            continue
        if _handle_agent_frontmatter(line, stripped, state):
            continue
        _process_agent_line(line, stripped, state)
    return "\n".join(_dedupe_blank_lines(state.minified))


def _token_stats(original: str, minified: str) -> tuple[int, int, int]:
    """Calcula tokens estimados de original/minificado y porcentaje ahorrado."""
    original_tokens = len(original) // 4
    minified_tokens = len(minified) // 4
    savings_pct = (
        round((1 - minified_tokens / max(original_tokens, 1)) * 100)
        if original_tokens > 0
        else 0
    )
    return original_tokens, minified_tokens, savings_pct


def compile_agent(agent_file: Path, dry_run: bool = False) -> Path | None:
    """Compilar un agent profile individual. Retorna ruta del .agent.min.md generado."""
    dst = agent_file.with_suffix('.agent.min.md')
    if not agent_file.exists():
        logger.warning("  Agent file not found: %s", agent_file)
        return None
    content = agent_file.read_text(encoding="utf-8")
    minified = minify_agent(content)
    original_tokens, minified_tokens, savings_pct = _token_stats(content, minified)
    if dry_run:
        logger.info(
            "  [DRY-RUN] %s: %d -> %d tokens (%d%% savings)",
            agent_file.stem, original_tokens, minified_tokens, savings_pct,
        )
        return dst
    dst.write_text(minified, encoding="utf-8")
    logger.info(
        "  ✓ %s: %d -> %d tokens (%d%% savings) -> %s",
        agent_file.stem, original_tokens, minified_tokens, savings_pct,
        dst.relative_to(PROJECT_ROOT),
    )
    return dst


def _build_parser() -> argparse.ArgumentParser:
    """Construye el parser CLI de compilacion de agentes."""
    parser = argparse.ArgumentParser(
        description="Compilar agent prompts .md a version minima .agent.min.md"
    )
    parser.add_argument("--role", type=str, default="", help="Compilar solo un rol (ej: quality-gate)")
    parser.add_argument("--dry-run", action="store_true", help="Mostrar que se compilaria sin escribir archivos")
    parser.add_argument("--all", action="store_true", help="Compilar todos los agentes (default)")
    return parser


def _select_agent_files(role: str) -> list[Path] | None:
    """Selecciona los agentes a compilar segun --role o todos."""
    if not role:
        return find_agent_files()
    agent_file = AGENTS_DIR / f"{role}.md"
    if not agent_file.exists():
        logger.error("Agent file not found: %s", agent_file)
        return None
    return [agent_file]


def _compile_agent_files(
    files: list[Path], dry_run: bool
) -> tuple[int, int, int]:
    """Compila archivos y retorna (compilados, chars_original, chars_min)."""
    total_original = 0
    total_minified = 0
    compiled = 0
    for f in files:
        result = compile_agent(f, dry_run=dry_run)
        if result:
            compiled += 1
            if not dry_run:
                total_original += len(f.read_text(encoding="utf-8"))
                if result.exists():
                    total_minified += len(result.read_text(encoding="utf-8"))
    return compiled, total_original, total_minified


def _log_compile_summary(
    compiled: int, total_original: int, total_minified: int, dry_run: bool
) -> None:
    """Registra el resumen final de la compilacion de agentes."""
    if compiled > 0 and not dry_run:
        total_savings = round((1 - total_minified / max(total_original, 1)) * 100)
        logger.info(
            "Done: %d agents compiled. Total savings: %d%% (%d -> %d chars)",
            compiled, total_savings, total_original, total_minified,
        )
    elif dry_run:
        logger.info("Dry-run complete. Use without --dry-run to write files.")


def main() -> None:
    """Punto de entrada CLI de compilacion de agentes."""
    args = _build_parser().parse_args()
    files = _select_agent_files(args.role)
    if files is None:
        return
    if not files:
        logger.warning("No agent files found in %s", AGENTS_DIR)
        return
    logger.info(
        "Compiling %d agent(s) from %s%s",
        len(files), AGENTS_DIR,
        " (DRY-RUN)" if args.dry_run else "",
    )
    compiled, total_original, total_minified = _compile_agent_files(files, args.dry_run)
    _log_compile_summary(compiled, total_original, total_minified, args.dry_run)


if __name__ == "__main__":
    main()
