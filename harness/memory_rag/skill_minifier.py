"""
Skill Minifier — Optimiza skills para eficiencia de tokens.

Basado en SkillReducer (arXiv:2603.29919, Mar 2026):
  - 48% de compresion en descripciones (stage 1: routing layer)
  - 39% de compresion en cuerpo (stage 2: body restructuring)
  - Progressive disclosure: estructurar skills en 3 niveles de detalle
  - Faithfulness checks: verificar que el skill comprimido mantiene semantica

Ahorro estimado: 40-50% de tokens en carga de skills.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from .skill_minifier_helpers import BodyOptions, compress_body

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Secciones que se eliminan en el minificado (no esenciales para ejecucion)
REMOVABLE_SECTIONS = [
    "ejemplo", "example", "tutorial", "referencia", "reference",
    "apendice", "appendix", "changelog", "historial",
    "ejemplos", "examples", "troubleshooting",
]

# Verbos no accionables que se eliminan de descripciones
FILLER_PATTERNS = [
    r"\b(este|esta|esta es|esto es|esta funcion|el proposito de)\b",
    r"\b(this is|this function|the purpose of|used for|designed to)\b",
    r"\b(se utiliza para|sirve para|permite|facilita)\b",
]

# Tags que se preservan obligatoriamente en minificado
PRESERVED_TAGS = [
    "name", "description", "version", "project_agnostic",
    "variables", "metadata",
]

# Lineas de markdown que se eliminan (decorativas)
DECORATIVE_LINES = [
    r"^---$",
    r"^```$",
    r"^\s*$",
    r"^\|.*\|$",        # tablas enteras se resumen
    r"^#+\s*$",
]

# Maximo de lineas de tabla a preservar en minificado (header + 3 rows)
MAX_TABLE_ROWS = 4


# ---------------------------------------------------------------------------
# Skill Minifier
# ---------------------------------------------------------------------------

class SkillMinifier:
    """
    Comprime SKILL.md files para reducir tokens.

    Dos etapas:
      1. Compresion de descripcion (routing layer)
      2. Compresion de cuerpo (body restructuring con progressive disclosure)

    Uso:
        minifier = SkillMinifier()
        minified = minifier.minify(skill_content)
        # minified tiene ~40-50% menos tokens
    """

    def __init__(
        self,
        preserve_frontmatter: bool = True,
        preserve_checklists: bool = True,
        preserve_code_blocks: bool = True,
        max_description_chars: int = 300,
        max_body_tokens: int = 1500,
    ) -> None:
        self.preserve_frontmatter = preserve_frontmatter
        self.preserve_checklists = preserve_checklists
        self.preserve_code_blocks = preserve_code_blocks
        self.max_description_chars = max_description_chars
        self.max_body_tokens = max_body_tokens
        self._stats: dict[str, Any] = {
            "minifications": 0,
            "total_chars_saved": 0,
            "total_chars_before": 0,
            "total_chars_after": 0,
        }

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def minify(self, content: str) -> str:
        """
        Comprime un SKILL.md completo.

        Args:
            content: Contenido original del SKILL.md.

        Returns:
            Version comprimida del skill.
        """
        before = len(content)
        frontmatter, body = self._split_frontmatter(content)
        compressed_fm = self._compress_frontmatter(frontmatter)
        compressed_body = self._compress_body(body)
        if compressed_fm:
            result = f"---\n{compressed_fm}\n---\n\n{compressed_body}"
        else:
            result = compressed_body
        self._record_stats(before, result)
        return result

    def _record_stats(self, before: int, result: str) -> None:
        """Actualiza contadores y loguea la compresion de una minificacion.

        Args:
            before: Caracteres antes de comprimir.
            result: Texto resultante de la compresion.
        """
        after = len(result)
        self._stats["minifications"] += 1
        self._stats["total_chars_before"] += before
        self._stats["total_chars_after"] += after
        self._stats["total_chars_saved"] += (before - after)
        compression_pct = (1 - after / max(before, 1)) * 100
        logger.debug(
            "SkillMinifier: %d -> %d chars (%.1f%% compression)",
            before, after, compression_pct,
        )

    def minify_file(self, src_path: str, dst_path: str | None = None) -> tuple[str, str]:
        """
        Comprime un archivo SKILL.md y opcionalmente lo guarda.

        Args:
            src_path: Ruta al SKILL.md original.
            dst_path: Ruta de salida (default: src_path reemplazando .md por .min.md).

        Returns:
            (ruta_origen, ruta_destino)
        """
        src = Path(src_path)
        if not src.exists():
            raise FileNotFoundError(f"Skill file not found: {src_path}")

        content = src.read_text(encoding="utf-8")
        minified = self.minify(content)

        if dst_path is None:
            dst_path = str(src.with_name(src.stem + ".min.md"))

        Path(dst_path).write_text(minified, encoding="utf-8")

        logger.info(
            "SkillMinifier: %s -> %s (%.1f%% compression)",
            src_path, dst_path,
            (1 - len(minified) / max(len(content), 1)) * 100,
        )
        return (str(src), dst_path)

    def get_compression_ratio(self, content: str) -> float:
        """Return compression ratio for content (0.0 = no compression, 1.0 = fully compressed)."""
        if not content:
            return 0.0
        minified = self.minify(content)
        return 1.0 - (len(minified) / len(content))

    def get_stats(self) -> dict[str, Any]:
        """Return minifier statistics."""
        stats = dict(self._stats)
        total_before = stats.get("total_chars_before", 1)
        if total_before > 0:
            stats["avg_compression_pct"] = round(
                stats["total_chars_saved"] / total_before * 100, 1
            )
        else:
            stats["avg_compression_pct"] = 0.0
        return stats

    # ------------------------------------------------------------------
    # Internal: Frontmatter compression
    # ------------------------------------------------------------------

    def _compress_frontmatter(self, frontmatter: str) -> str:
        """Comprime el frontmatter conservando solo tags esenciales.

        Stage 1: recorta ``description`` a ``max_description_chars`` y elimina
        campos redundantes; conserva arrays multilinea de tags permitidos.

        Args:
            frontmatter: Bloque YAML del frontmatter.

        Returns:
            Frontmatter comprimido.
        """
        if not frontmatter:
            return ""
        compressed_lines: list[str] = []
        in_multiline = False
        for line in frontmatter.split("\n"):
            in_multiline = self._compress_fm_line(line, in_multiline, compressed_lines)
        return "\n".join(compressed_lines)

    def _compress_fm_line(
        self,
        line: str,
        in_multiline: bool,
        out: list[str],
    ) -> bool:
        """Procesa una linea de frontmatter y actualiza el estado multilinea.

        Args:
            line: Linea original del frontmatter.
            in_multiline: Indica si la linea previa abrio un array YAML.
            out: Lista acumuladora de lineas comprimidas.

        Returns:
            Nuevo estado multilinea tras procesar la linea.
        """
        line_stripped = line.strip()
        if in_multiline and line_stripped.startswith("- "):
            out.append(line)
            return True
        if ":" in line_stripped:
            return self._compress_fm_key(line, line_stripped, out)
        if line_stripped and not line_stripped.startswith("#"):
            out.append(line)
        return False

    def _compress_fm_key(self, line: str, line_stripped: str, out: list[str]) -> bool:
        """Procesa una linea de frontmatter con clave ``key: valor``.

        Args:
            line: Linea original del frontmatter.
            line_stripped: Linea sin espacios en extremos.
            out: Lista acumuladora de lineas comprimidas.

        Returns:
            True si la clave abre un array multilinea; False en otro caso.
        """
        key = line_stripped.split(":")[0].strip()
        if key not in PRESERVED_TAGS:
            return False
        if key == "description":
            value = line_stripped.split(":", 1)[1].strip().strip('"\'')
            compressed = self._compress_description(value)
            out.append(f'  description: "{compressed}"')
            return False
        out.append(line)
        return key in ("tags", "dependencies", "variables", "inherit")

    def _compress_description(self, description: str) -> str:
        """
        Comprimir description eliminando filler words y acortando.
        SkillReducer reporta ~48% compresion en descripciones.
        """
        # Limpiar patterns filler
        for pattern in FILLER_PATTERNS:
            description = re.sub(pattern, "", description, flags=re.IGNORECASE)

        # Limpiar espacios multiples
        description = re.sub(r"\s+", " ", description).strip()

        # Truncar si excede maximo
        if len(description) > self.max_description_chars:
            # Truncar en el ultimo punto o espacio
            truncated = description[:self.max_description_chars]
            last_dot = truncated.rfind(".")
            if last_dot > self.max_description_chars // 2:
                truncated = truncated[:last_dot + 1]
            else:
                last_space = truncated.rfind(" ")
                if last_space > 0:
                    truncated = truncated[:last_space]
            description = truncated.strip()

        return description

    # ------------------------------------------------------------------
    # Internal: Body compression
    # ------------------------------------------------------------------

    def _compress_body(self, body: str) -> str:
        """Stage 2: Comprime cuerpo del skill (secciones, tablas, decorativas)."""
        options = BodyOptions(
            preserve_code_blocks=self.preserve_code_blocks,
            preserve_checklists=self.preserve_checklists,
            removable_sections=tuple(REMOVABLE_SECTIONS),
            decorative_lines=tuple(DECORATIVE_LINES),
            compress_table=self._compress_table,
        )
        return compress_body(body, options)

    def _compress_table(self, table_lines: list[str]) -> list[str]:
        """
        Comprimir tabla markdown.
        Mantener header + separator + primeras MAX_TABLE_ROWS filas.
        """
        if len(table_lines) <= MAX_TABLE_ROWS:
            return table_lines

        # Separator line (|---|)
        sep_idx = None
        for i, line in enumerate(table_lines):
            if re.match(r"^\|[\s\-:]+\|", line):
                sep_idx = i
                break

        if sep_idx is None:
            # No hay separator, solo mantener primeras filas
            return table_lines[:MAX_TABLE_ROWS]

        # Mantener header + separator + primeras (MAX_TABLE_ROWS - 2) data rows
        data_rows = table_lines[sep_idx + 1:]
        kept = table_lines[:sep_idx + 1]  # header + separator
        kept.extend(data_rows[:MAX_TABLE_ROWS - 2])

        if len(data_rows) > MAX_TABLE_ROWS - 2:
            kept.append(f"| _... {len(data_rows) - MAX_TABLE_ROWS + 2} more rows_ |")

        return kept

    @staticmethod
    def _split_frontmatter(content: str) -> tuple[str, str]:
        """Split YAML frontmatter from body."""
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                return parts[1].strip(), parts[2].strip()
        return "", content


# ---------------------------------------------------------------------------
# Batch minifier
# ---------------------------------------------------------------------------

def minify_all_skills(
    skills_dir: str = ".opencode/skills",
    dry_run: bool = True,
) -> dict[str, Any]:
    """
    Minifica todos los SKILL.md en un directorio de skills.

    Args:
        skills_dir: Directorio base de skills.
        dry_run: Si True, solo reporta sin escribir.

    Returns:
        Dict con estadisticas de compresion por skill.
    """
    base = Path(skills_dir)
    if not base.exists():
        logger.warning("Skills directory not found: %s", skills_dir)
        return {}
    minifier = SkillMinifier()
    results, total_before, total_after = _collect_minified_skills(
        base, minifier, dry_run
    )
    results["_total"] = _total_entry(total_before, total_after, len(results))
    return results


def _total_entry(total_before: int, total_after: int, skills_count: int) -> dict[str, Any]:
    """Construye el resumen agregado de compresion del lote.

    Args:
        total_before: Suma de caracteres antes en todos los skills.
        total_after: Suma de caracteres despues en todos los skills.
        skills_count: Cantidad de skills procesados.

    Returns:
        Dict con totales y porcentaje de compresion global.
    """
    return {
        "before_chars": total_before,
        "after_chars": total_after,
        "compression_pct": round(
            (1 - total_after / max(total_before, 1)) * 100, 1
        ),
        "skills_count": skills_count,
    }


def _collect_minified_skills(
    base: Path, minifier: SkillMinifier, dry_run: bool
) -> tuple[dict[str, Any], int, int]:
    """Recorre el directorio de skills y minifica cada SKILL.md.

    Args:
        base: Directorio base de skills.
        minifier: Instancia de ``SkillMinifier`` reutilizada.
        dry_run: Si True, no escribe archivos ``SKILL.min.md``.

    Returns:
        Tuple ``(resultados_por_skill, total_antes, total_despues)``.
    """
    results: dict[str, Any] = {}
    total_before = 0
    total_after = 0
    for skill_dir in base.iterdir():
        if not skill_dir.is_dir():
            continue
        stats = _minify_skill_dir(skill_dir, minifier, dry_run)
        if stats is None:
            continue
        before, after = stats
        total_before += before
        total_after += after
        results[skill_dir.name] = _compression_entry(before, after)
    return results, total_before, total_after


def _minify_skill_dir(
    skill_dir: Path, minifier: SkillMinifier, dry_run: bool
) -> tuple[int, int] | None:
    """Minifica el ``SKILL.md`` de un directorio de skill.

    Args:
        skill_dir: Directorio de un skill.
        minifier: Instancia de ``SkillMinifier``.
        dry_run: Si True, no escribe el resultado.

    Returns:
        ``(antes, despues)`` en caracteres o None si no aplica.
    """
    src = skill_dir / "SKILL.md"
    if not src.exists():
        return None
    content = src.read_text(encoding="utf-8")
    before = len(content)
    minified = minifier.minify(content)
    after = len(minified)
    if src.stem.endswith(".min"):
        return None
    if not dry_run:
        dst = skill_dir / "SKILL.min.md"
        dst.write_text(minified, encoding="utf-8")
        logger.info("  Wrote %s (%.1f%%)", dst, (1 - after / max(before, 1)) * 100)
    return before, after


def _compression_entry(before: int, after: int) -> dict[str, Any]:
    """Construye el resumen de compresion de un skill.

    Args:
        before: Caracteres antes de minificar.
        after: Caracteres despues de minificar.

    Returns:
        Dict con ``before_chars``, ``after_chars`` y ``compression_pct``.
    """
    return {
        "before_chars": before,
        "after_chars": after,
        "compression_pct": round((1 - after / max(before, 1)) * 100, 1),
    }
