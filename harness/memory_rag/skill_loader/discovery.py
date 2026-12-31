"""Mixin de discovery para ``LazySkillLoader``.

Extraido mecanicamente de ``skill_loader.py`` (regla AGR < 500 lineas).
Contiene el descubrimiento de skills en el directorio y la extraccion de
la description del frontmatter como mixin para que ``LazySkillLoader``
(en ``core.py``) conserve la misma API publica y privada sin cambios de
logica ni de firmas.
"""
from __future__ import annotations

import logging
import re
from pathlib import Path

from .constants import SKILL_DOMAIN_MAP, TIER1_TOKENS_PER_SKILL
from .models import SkillInfo

logger = logging.getLogger("harness.memory_rag.skill_loader")


class _DiscoveryMixin:
    """Metodos de discovery de skills para ``LazySkillLoader``."""

    # ------------------------------------------------------------------
    # Discovery
    # ------------------------------------------------------------------

    def discover_skills(self) -> None:
        """Discover all skills in the skills directory."""
        if not self._skills_dir.exists():
            logger.warning("Skills directory not found: %s", self._skills_dir)
            return
        for skill_dir in sorted(self._skills_dir.iterdir()):
            if not skill_dir.is_dir():
                continue
            self._skills[skill_dir.name] = self._load_skill(skill_dir)

    def _load_skill(self, skill_dir: Path) -> SkillInfo:
        """Carga un skill desde su directorio (SKILL.md o SKILL.min.md).

        Args:
            skill_dir: Directorio del skill.

        Returns:
            SkillInfo con descripcion, dominio y contenido de tiers 2/3.
        """
        full_file = skill_dir / "SKILL.md"
        min_file = skill_dir / "SKILL.min.md"
        name = skill_dir.name
        content_full = full_file.read_text(encoding="utf-8") if full_file.exists() else None
        content_min = min_file.read_text(encoding="utf-8") if min_file.exists() else None
        description = self._description_for(name, content_full, content_min)
        skill = SkillInfo(
            name=name,
            description=description,
            tier=1,
            tokens=TIER1_TOKENS_PER_SKILL,
            domain=SKILL_DOMAIN_MAP.get(name, ["general"]),
        )
        if content_full is not None:
            skill.content_tier3 = content_full
        skill.content_tier2 = content_min if content_min is not None else (content_full or "")
        return skill

    def _description_for(
        self,
        name: str,
        content_full: str | None,
        content_min: str | None,
    ) -> str:
        """Extrae la descripcion del frontmatter o usa un fallback.

        Args:
            name: Nombre del skill.
            content_full: Contenido de SKILL.md si existe.
            content_min: Contenido de SKILL.min.md si existe.

        Returns:
            Descripcion extraida o ``Skill: <name>`` por defecto.
        """
        if content_full is not None:
            description = self._extract_description(content_full)
        elif content_min is not None:
            description = self._extract_description(content_min)
        else:
            description = ""
        return description or f"Skill: {name}"

    @staticmethod
    def _extract_description(content: str) -> str:
        """Extract 'description' field from YAML frontmatter."""
        match = re.search(
            r'description:\s*"([^"]*)"',
            content,
        )
        if match:
            return match.group(1)
        match = re.search(
            r"description:\s*'([^']*)'",
            content,
        )
        if match:
            return match.group(1)
        match = re.search(
            r"description:\s*(.+)",
            content,
        )
        if match:
            return match.group(1).strip()
        return ""
