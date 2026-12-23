"""Helpers puros y ``AgentConfig`` de ``skill_bundler``.

WHAT: similitud Jaccard por nombre, deduplicacion de near-duplicates y dataclass.
WHY: separar helpers de la fachada sin ciclos de imports.
WHERE: importado por ``skill_bundler``.
"""

from __future__ import annotations

from dataclasses import dataclass

from harness.orchestrator.keyword_match import normalize
from harness.orchestrator.skill_bundler_data import _NEAR_DUPLICATE_THRESHOLD


def _name_tokens(name: str) -> frozenset[str]:
    """Tokeniza el nombre de un skill (normalizado) para comparar por Jaccard.

    Args:
        name: Nombre del skill (p. ej. ``"security-audit"``).

    Returns:
        Conjunto de tokens normalizados; ``frozenset()`` si el nombre es vacio.
    """
    return frozenset(normalize(name).split())


def _jaccard(left: frozenset[str], right: frozenset[str]) -> float:
    """Calcula la similitud Jaccard entre dos conjuntos de tokens.

    Args:
        left: Primer conjunto de tokens.
        right: Segundo conjunto de tokens.

    Returns:
        ``|interseccion| / |union|`` en ``[0.0, 1.0]``; ``1.0`` si ambos son
        vacios.
    """
    if not left and not right:
        return 1.0
    union = left | right
    if not union:
        return 0.0
    return len(left & right) / len(union)


def _deduplicate_near_duplicates(names: list[str]) -> list[str]:
    """Elimina skills near-duplicadas conservando la canonica (la primera).

    Args:
        names: Nombres de skills en orden canonico (registry/dominio).

    Returns:
        Lista sin near-duplicates (Jaccard de tokens del nombre
        ``>= _NEAR_DUPLICATE_THRESHOLD``), preservando el orden de entrada.
    """
    kept: list[str] = []
    kept_tokens: list[frozenset[str]] = []
    for name in names:
        tokens = _name_tokens(name)
        is_duplicate = any(
            _jaccard(tokens, seen) >= _NEAR_DUPLICATE_THRESHOLD for seen in kept_tokens
        )
        if is_duplicate:
            continue
        kept.append(name)
        kept_tokens.append(tokens)
    return kept

@dataclass
class AgentConfig:
    """
    Configuracion de un agente compuesto dinamicamente desde skills.
    
    Attributes:
        name: Nombre del agente (builder, scientist, guardian, evolve).
        lead_skill: Skill principal que define el proposito del agente.
        bundled_skills: Skills adicionales que el agente debe cargar.
        domain: Dominio detectado de la tarea.
    """
    name: str
    lead_skill: str
    bundled_skills: list[str]
    domain: str
