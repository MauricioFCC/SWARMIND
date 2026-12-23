"""Mixin de carga por niveles (tiers) para ``LazySkillLoader``.

Extraido mecanicamente de ``skill_loader.py`` (regla AGR < 500 lineas).
Contiene los metodos de carga Tier 1/2/3 (progressive disclosure) como
mixin para que ``LazySkillLoader`` (en ``core.py``) conserve la misma
API publica y privada sin cambios de logica ni de firmas.
"""
from __future__ import annotations

import logging
from typing import Any

from .constants import (
    ALWAYS_LOAD_SKILLS,
    DOMAIN_TRIGGERED_SKILLS,
    TIER2_TOKENS_PER_SKILL,
    TIER3_TOKENS_PER_SKILL,
)

logger = logging.getLogger("harness.memory_rag.skill_loader")


class _TierMixin:
    """Metodos de carga por tiers para ``LazySkillLoader``."""

    # ------------------------------------------------------------------
    # Tier 1: Always in prompt (name + description only)
    # ------------------------------------------------------------------

    def get_tier1_prompt(
        self,
        domain_filter: list[str] | None = None,
    ) -> str:
        """Construye la seccion Tier 1: nombres + descripciones de skills.

        Args:
            domain_filter: Dominios a incluir; None lista todos los skills.

        Returns:
            String con la lista de skills (~50 tokens por skill).
        """
        lines = [
            "## Available Skills",
            "",
            "Skills are loaded on-demand. Only load what you need.",
            "",
        ]
        included = 0
        for name, skill in sorted(self._skills.items()):
            if not self._is_tier1_included(skill, domain_filter):
                continue
            lines.append(self._format_tier1_line(name, skill, domain_filter))
            included += 1
        lines.append("")
        if included > 0:
            lines.append("To load a skill: `/load <skill_name>` or use it naturally.")
        result = "\n".join(lines)
        self._stats["tier1_tokens"] = len(result) // 4
        return result

    @staticmethod
    def _is_tier1_included(skill: Any, domain_filter: list[str] | None) -> bool:
        """Indica si un skill pasa el filtro de dominio del Tier 1.

        Args:
            skill: Skill candidato con atributo ``domain``.
            domain_filter: Dominios permitidos o None.

        Returns:
            True si el skill debe listarse.
        """
        return not (domain_filter and not any(d in domain_filter for d in skill.domain))

    @staticmethod
    def _format_tier1_line(
        name: str, skill: Any, domain_filter: list[str] | None
    ) -> str:
        """Formatea la linea de listado de un skill del Tier 1.

        Args:
            name: Nombre del skill.
            skill: Skill con atributo ``description``.
            domain_filter: Dominios permitidos o None.

        Returns:
            Linea markdown de listado del skill.
        """
        if domain_filter is None and name in DOMAIN_TRIGGERED_SKILLS:
            return f"- **{name}**: {skill.description[:150]} [lazy]"
        return f"- **{name}**: {skill.description[:200]}"

    # ------------------------------------------------------------------
    # Tier 2: On-demand (minified content)
    # ------------------------------------------------------------------

    def load_tier2(
        self,
        skill_names: list[str],
        force: bool = False,
    ) -> dict[str, bool]:
        """Carga skills en Tier 2 (contenido minificado).

        Args:
            skill_names: Lista de nombres de skills a cargar.
            force: Si True, recarga aunque ya esten cargados.

        Returns:
            {skill_name: exito}.
        """
        results: dict[str, bool] = {}
        for name in skill_names:
            if name not in self._skills:
                results[name] = False
                continue
            results[name] = self._load_skill_tier2(name, force)
        return results

    def _load_skill_tier2(self, name: str, force: bool) -> bool:
        """Carga un skill individual en Tier 2 o degrada a Tier 3.

        Args:
            name: Nombre del skill (debe existir en ``self._skills``).
            force: Si True, recarga aunque ya este en Tier 2+.

        Returns:
            True si el skill quedo cargado en Tier 2 o 3.
        """
        skill = self._skills[name]
        if skill.tier >= 2 and not force:
            return True
        if skill.content_tier2:
            skill.tier = 2
            skill.tokens = TIER2_TOKENS_PER_SKILL
            skill.loaded = True
            self._active_skills[name] = skill
            self._stats["loads_tier2"] += 1
            logger.debug("LazySkillLoader: loaded '%s' at tier 2", name)
            return True
        if skill.content_tier3:
            self.load_tier3([name])
            return True
        return False

    def load_tier3(
        self,
        skill_names: list[str],
    ) -> dict[str, bool]:
        """
        Load skills at Tier 3 (full content).
        For complex tasks that need the complete skill definition.
        """
        results: dict[str, bool] = {}

        for name in skill_names:
            if name not in self._skills:
                results[name] = False
                continue

            skill = self._skills[name]

            if skill.content_tier3:
                skill.tier = 3
                skill.tokens = TIER3_TOKENS_PER_SKILL
                skill.loaded = True
                self._active_skills[name] = skill
                self._stats["loads_tier3"] += 1
                results[name] = True
                logger.debug("LazySkillLoader: loaded '%s' at tier 3", name)
            else:
                results[name] = False

        return results

    def load_for_domain(
        self,
        domains: list[str],
        tier: int = 2,
    ) -> dict[str, int]:
        """Carga todos los skills relevantes para los dominios dados.

        Args:
            domains: Lista de dominios (ej. ["trading", "general"]).
            tier: Tier objetivo (2 o 3).

        Returns:
            {skill_name: tier_loaded}.
        """
        to_load = self._collect_domain_skills(domains, tier)
        loaded = self.load_tier2(to_load) if tier == 2 else self.load_tier3(to_load)
        results: dict[str, int] = {}
        for name, success in loaded.items():
            if success:
                results[name] = tier
        for name in ALWAYS_LOAD_SKILLS:
            skill = self._skills.get(name)
            if skill and skill.tier >= 2:
                results[name] = skill.tier
        return results

    def _collect_domain_skills(self, domains: list[str], tier: int) -> list[str]:
        """Recolecta skills always-loaded o disparados por dominio a cargar.

        Args:
            domains: Lista de dominios solicitados.
            tier: Tier objetivo (2 o 3).

        Returns:
            Lista de nombres de skills pendientes de carga.
        """
        to_load: list[str] = []
        for name, skill in self._skills.items():
            if name in ALWAYS_LOAD_SKILLS:
                if skill.tier < 2:
                    to_load.append(name)
                continue
            if name not in DOMAIN_TRIGGERED_SKILLS:
                continue
            if any(domain in skill.domain for domain in domains) and skill.tier < tier:
                to_load.append(name)
        return to_load
