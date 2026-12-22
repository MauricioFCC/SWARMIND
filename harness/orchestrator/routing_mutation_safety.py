"""routing_mutation_safety.py — Gate de seguridad y allowlist de routing.

WHAT: Vecinos semanticos derivados de registros reales, carga de agentes de
``.opencode/agents``, allowlist por defecto y validacion de genomas contra
allowlist y marcadores prohibidos (acciones irreversibles/secretos).
WHY: Toda variante mutada debe ser reversible y trazable antes de archivarse
o promoverse (SEG/SBX/GATE).
WHERE: Consumido por ``routing_mutation_evaluate`` y re-exportado por la
fachada ``routing_mutation``.
"""

from __future__ import annotations

from harness.orchestrator.agent_selector import AGENT_KEYWORDS
from harness.orchestrator.routing_mutation_descriptor import _SKILL_DOMAIN
from harness.orchestrator.routing_mutation_schema import (
    _AGENTS_DIR,
    SAFE_REASON,
    RoutingGenome,
    SafetyAllowlist,
    logger,
)
from harness.orchestrator.skill_bundler import DOMAIN_SKILLS, SKILL_TO_AGENT


def build_semantic_neighbors() -> dict[str, tuple[str, ...]]:
    """Vecinos semanticos por skill/agente reutilizando registros existentes.

    Skills: co-ocurrencia en ``DOMAIN_SKILLS``. Agentes: solape de keywords en
    ``AGENT_KEYWORDS`` (DRY con skill_bundler/agent_selector, sin duplicar).

    Returns:
        Mapa nombre -> tupla ordenada de vecinos (determinista).
    """
    neighbors: dict[str, set[str]] = {}
    for skills in DOMAIN_SKILLS.values():
        members = set(skills)
        for skill in skills:
            neighbors.setdefault(skill, set()).update(members - {skill})
    agent_keywords = {agent: set(kws) for agent, kws in AGENT_KEYWORDS.items()}
    for agent, keywords in agent_keywords.items():
        related = {
            other
            for other, other_kw in agent_keywords.items()
            if other != agent and keywords & other_kw
        }
        neighbors.setdefault(agent, set()).update(related)
    return {name: tuple(sorted(vals)) for name, vals in sorted(neighbors.items())}


def _load_agent_names() -> frozenset[str]:
    """Carga los nombres de agentes registrados en ``.opencode/agents``.

    Returns:
        Nombres de agentes (excluye variantes ``*.agent.min.md``); vacio si
        el directorio no existe.
    """
    if not _AGENTS_DIR.is_dir():
        logger.debug("routing_mutation: sin directorio de agentes %s", _AGENTS_DIR)
        return frozenset()
    try:
        names = {
            path.name[: -len(".md")]
            for path in _AGENTS_DIR.glob("*.md")
            if not path.name.endswith(".agent.min.md")
        }
    except OSError as exc:
        logger.warning("routing_mutation: no se pudo listar agentes (%s)", exc)
        return frozenset()
    return frozenset(names)


def default_allowlist() -> SafetyAllowlist:
    """Allowlist por defecto desde los registros reales del repo.

    Returns:
        SafetyAllowlist con skills registradas (``SKILL_TO_AGENT`` +
        ``DOMAIN_SKILLS``) y agentes de ``.opencode/agents``.
    """
    skills = frozenset(SKILL_TO_AGENT) | frozenset(_SKILL_DOMAIN)
    agents = frozenset(AGENT_KEYWORDS) | _load_agent_names()
    return SafetyAllowlist(skills=frozenset(skills), agents=frozenset(agents))


def _first_allowlist_violation(
    genome: RoutingGenome, allowlist: SafetyAllowlist
) -> str | None:
    """Detecta la primera skill/agente fuera de la allowlist.

    Args:
        genome: Genoma a validar.
        allowlist: Skills y agentes permitidos.

    Returns:
        Mensaje WHAT+WHY+WHERE de la violacion, o None si todo esta permitido.
    """
    unknown_skills = tuple(s for s in genome.skills if s not in allowlist.skills)
    if unknown_skills:
        return (
            f"WHAT: skills fuera de allowlist {unknown_skills}. "
            "WHY: mutar hacia capacidades desconocidas saltaria los gates. "
            "WHERE: routing_mutation.is_safe"
        )
    unknown_agents = tuple(a for a in genome.agents if a not in allowlist.agents)
    if unknown_agents:
        return (
            f"WHAT: agentes fuera de allowlist {unknown_agents}. "
            "WHY: el routing solo admite agentes registrados/reversibles. "
            "WHERE: routing_mutation.is_safe"
        )
    return None


def _first_forbidden_marker(
    genome: RoutingGenome, markers: frozenset[str]
) -> str | None:
    """Detecta el primer token prohibido (irreversible/secret) del genoma.

    Args:
        genome: Genoma a inspeccionar.
        markers: Marcadores prohibidos.

    Returns:
        Primer marcador hallado (orden determinista), o None.
    """
    haystack = " ".join(
        (*genome.skills, *genome.agents, genome.persona, genome.topology)
    ).lower()
    for marker in sorted(markers):
        if marker in haystack:
            return marker
    return None


def is_safe(
    genome: RoutingGenome,
    *,
    allowlist: SafetyAllowlist,
) -> tuple[bool, str]:
    """Valida el genoma contra allowlist y marcadores prohibidos.

    Args:
        genome: Genoma a validar.
        allowlist: Skills/agentes permitidos y marcadores prohibidos.

    Returns:
        ``(True, SAFE_REASON)`` si es seguro; ``(False, motivo)`` con WHAT+WHY+
        WHERE si viola allowlist o toca acciones irreversibles/secretos.
    """
    violation = _first_allowlist_violation(genome, allowlist)
    if violation is not None:
        return False, violation
    marker = _first_forbidden_marker(genome, allowlist.forbidden_markers)
    if marker is not None:
        return False, (
            f"WHAT: token prohibido {marker!r} en el genoma. "
            "WHY: acciones irreversibles o acceso a secretos violan SEG/SBX. "
            "WHERE: routing_mutation.is_safe"
        )
    return True, SAFE_REASON
