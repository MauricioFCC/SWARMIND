"""Constantes y modelo de reporte de ``SkillFrontmatterValidator``.

Submodulo de ``skill_frontmatter.py`` (SP-18): constantes del estandar
agentskills.io y el dataclass inmutable ``SkillReport``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

# Regex del nombre valido: letra/digito inicial, luego lowercase-hyphen.
SKILL_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")

# Prefijo SDO (Skill Discovery Optimization, patron obra/superpowers 2026):
# la description debe empezar con la condicion de disparo ("Usar cuando") y
# NO resumir el workflow del skill (el agente sigue la description y salta
# el cuerpo). Warning L1: mejora recomendada, no invalida (la spec no exige).
SDO_PREFIX = "usar cuando"

# Verbos accionables en espanol que deben aparecer en la description.
ACTION_VERBS: frozenset[str] = frozenset(
    {
        "analiza",
        "genera",
        "implementa",
        "revisa",
        "investiga",
        "optimiza",
        "audita",
        "construye",
        "traduce",
        "resume",
        "valida",
        "diseña",
        "parsea",
        "extrae",
    }
)

MIN_DESCRIPTION_LEN = 10
MAX_DESCRIPTION_LEN = 1024
MAX_NAME_LEN = 64
FRONTMATTER_DELIM = "---"
SKILL_MD_FILENAME = "SKILL.md"

# Directorios opcionales recomendados por el estandar (warning si faltan).
OPTIONAL_SKILL_DIRS: tuple[str, ...] = ("references", "scripts", "assets")


@dataclass(frozen=True)
class SkillReport:
    """Resultado inmutable de la validacion de un skill.

    Attributes:
        skill_name: Nombre declarado en el frontmatter (o dirname si falta).
        path: Ruta al archivo SKILL.md validado.
        valid: True si no hay errores (puede haber warnings).
        errors: Tupla de mensajes WHAT+WHY+WHERE que invalidan el skill.
        warnings: Tupla de mejoras recomendadas que no invalidan.
        frontmatter: Dict YAML parseado, o None si no fue posible.
    """

    skill_name: str
    path: str
    valid: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    frontmatter: dict[str, Any] | None

    def summary(self) -> str:
        """Devuelve una linea legible con el estado del skill.

        Returns:
            Linea del estilo ``[valid] nombre (ruta) errors=N warnings=M``.
        """
        estado = "valid" if self.valid else "invalid"
        return (
            f"[{estado}] {self.skill_name} ({self.path}) "
            f"errors={len(self.errors)} warnings={len(self.warnings)}"
        )
