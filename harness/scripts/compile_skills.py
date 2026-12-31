#!/usr/bin/env python3
"""
compile_skills.py — Pre-compila skills .md a version minimal (.min.md).

Lee skills de `.opencode/skills/{role}/SKILL.md` y genera
`.opencode/skills/{role}/SKILL.min.md` con solo:
  - Secciones de pasos (## ...)
  - Checklists (- [ ] ...)
  - Variables ({{ ... }})
  - Guardrails (✅, ⚠️, ❌)
  - Frontmatter (--- ... ---) reducido (solo name, description)

Modo de uso:
    python harness/scripts/compile_skills.py
    python harness/scripts/compile_skills.py --role software-engineer  # solo uno
    python harness/scripts/compile_skills.py --dry-run  # mostrar que se compilaria sin escribir

Ahorro estimado: 40-60% de tokens en carga de skills.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

# Raiz del proyecto
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent  # Swarmind/
SKILLS_DIR = PROJECT_ROOT / ".opencode" / "skills"

# Frontmatter keys que preservar en version minificada
KEEP_FRONTMATTER_KEYS = {"name", "description", "model", "provider"}


def find_skill_dirs(base: Path = SKILLS_DIR) -> list[Path]:
    """Encontrar todos los directorios de skills que contienen SKILL.md."""
    if not base.exists():
        logger.warning("Skills directory not found: %s", base)
        return []
    return sorted(
        d for d in base.iterdir() if d.is_dir() and (d / "SKILL.md").exists()
    )


class _SkillMinifyState:
    """Estado mutable de la minificacion de un skill."""

    def __init__(self) -> None:
        """Inicializa contadores y banderas del parser de lineas."""
        self.minified: list[str] = []
        self.in_frontmatter = False
        self.frontmatter_ended = False
        self.in_mermaid = False
        self.in_code_block = False
        self.code_block_lines = 0


def _is_skill_structural_line(stripped: str) -> bool:
    """Indica si una linea estructurada de skill debe preservarse siempre."""
    return any([
        stripped.startswith("##"),
        stripped.startswith("- [ ]"),
        stripped.startswith("- [x]"),
        "{{" in stripped,
        "}}" in stripped,
        stripped.startswith("✅"),
        stripped.startswith("⚠️"),
        stripped.startswith("❌"),
        "file://" in stripped,
        stripped.startswith("|"),
        stripped.startswith(">"),
    ])


def _handle_skill_blocks(
    line: str, stripped: str, state: _SkillMinifyState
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
        return True
    if state.in_code_block:
        state.code_block_lines += 1
        if state.code_block_lines <= 3:
            state.minified.append(line)
        return True
    return False


def _handle_skill_frontmatter(
    line: str, stripped: str, state: _SkillMinifyState
) -> bool:
    """Procesa frontmatter preservando solo las claves importantes."""
    if stripped == "---" and not state.frontmatter_ended:
        if not state.in_frontmatter:
            state.in_frontmatter = True
            state.minified.append("---")
        else:
            state.in_frontmatter = False
            state.frontmatter_ended = True
            state.minified.append("---")
        return True
    if state.in_frontmatter:
        for key in KEEP_FRONTMATTER_KEYS:
            if stripped.startswith(key + ":"):
                state.minified.append(line)
                break
        return True
    return False


def _dedupe_skill_blank_lines(lines: list[str]) -> list[str]:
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


def minify_skill(md_content: str) -> str:
    """Compila skill a version minima para contexto del agente.

    Preserva frontmatter reducido, secciones, checklists, variables,
    guardrails y referencias file://; omite mermaid y ejemplos largos.
    """
    state = _SkillMinifyState()
    for line in md_content.split("\n"):
        stripped = line.strip()
        if _handle_skill_blocks(line, stripped, state):
            continue
        if _handle_skill_frontmatter(line, stripped, state):
            continue
        if _is_skill_structural_line(stripped):
            state.minified.append(line)
            continue
        if stripped == "" and state.minified and state.minified[-1].strip():
            state.minified.append(line)
    return "\n".join(_dedupe_skill_blank_lines(state.minified))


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


def compile_skill(skill_dir: Path, dry_run: bool = False) -> Path | None:
    """Compilar un skill individual. Retorna ruta del .min.md generado."""
    src = skill_dir / "SKILL.md"
    dst = skill_dir / "SKILL.min.md"
    if not src.exists():
        logger.warning("  SKILL.md not found in %s", skill_dir)
        return None
    content = src.read_text(encoding="utf-8")
    minified = minify_skill(content)
    original_tokens, minified_tokens, savings_pct = _token_stats(content, minified)
    if dry_run:
        logger.info(
            "  [DRY-RUN] %s: %d -> %d tokens (%d%% savings)",
            skill_dir.name, original_tokens, minified_tokens, savings_pct,
        )
        return dst
    dst.write_text(minified, encoding="utf-8")
    logger.info(
        "  ✓ %s: %d -> %d tokens (%d%% savings) -> %s",
        skill_dir.name, original_tokens, minified_tokens, savings_pct,
        dst.relative_to(PROJECT_ROOT),
    )
    return dst


def _build_parser() -> argparse.ArgumentParser:
    """Construye el parser CLI de compilacion de skills."""
    parser = argparse.ArgumentParser(
        description="Compilar skills .md a version minima .min.md"
    )
    parser.add_argument("--role", type=str, default="", help="Compilar solo un rol (ej: software-engineer)")
    parser.add_argument("--dry-run", action="store_true", help="Mostrar que se compilaria sin escribir archivos")
    parser.add_argument("--all", action="store_true", help="Compilar todos los skills (default)")
    return parser


def _select_skill_dirs(role: str) -> list[Path] | None:
    """Selecciona los directorios de skills a compilar segun --role."""
    if not role:
        return find_skill_dirs()
    skill_dir = SKILLS_DIR / role
    if not skill_dir.exists():
        logger.error("Skill directory not found: %s", skill_dir)
        return None
    return [skill_dir]


def _compile_skill_dirs(
    dirs: list[Path], dry_run: bool
) -> tuple[int, int, int]:
    """Compila directorios y retorna (compilados, chars_original, chars_min)."""
    total_original = 0
    total_minified = 0
    compiled = 0
    for d in dirs:
        result = compile_skill(d, dry_run=dry_run)
        if result:
            compiled += 1
            src = d / "SKILL.md"
            dst = d / "SKILL.min.md"
            if src.exists():
                total_original += len(src.read_text(encoding="utf-8"))
            if dst.exists():
                total_minified += len(dst.read_text(encoding="utf-8"))
    return compiled, total_original, total_minified


def _log_compile_summary(
    compiled: int, total_original: int, total_minified: int, dry_run: bool
) -> None:
    """Registra el resumen final de la compilacion de skills."""
    if compiled > 0 and not dry_run:
        total_savings = round((1 - total_minified / max(total_original, 1)) * 100)
        logger.info(
            "Done: %d skills compiled. Total savings: %d%% (%d -> %d chars)",
            compiled, total_savings, total_original, total_minified,
        )
    elif dry_run:
        logger.info("Dry-run complete. Use without --dry-run to write files.")


def main() -> None:
    """Punto de entrada CLI de compilacion de skills."""
    args = _build_parser().parse_args()
    dirs = _select_skill_dirs(args.role)
    if dirs is None:
        return
    if not dirs:
        logger.warning("No skill directories found in %s", SKILLS_DIR)
        return
    logger.info(
        "Compiling %d skill(s) from %s%s",
        len(dirs), SKILLS_DIR,
        " (DRY-RUN)" if args.dry_run else "",
    )
    compiled, total_original, total_minified = _compile_skill_dirs(dirs, args.dry_run)
    _log_compile_summary(compiled, total_original, total_minified, args.dry_run)


if __name__ == "__main__":
    main()
