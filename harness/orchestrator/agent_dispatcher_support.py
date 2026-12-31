"""Soporte de AgentDispatcher: constantes, veto duro e herencia de skills.

WHAT: agrupa las constantes y helpers sin estado que usa ``AgentDispatcher``.
WHY: reduce la fachada a <=500 lineas sin cambiar el comportamiento.
WHERE: importado por ``agent_dispatcher`` y su mixin de skills.
"""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Any

from harness.context.skill_inherit import (
    CompositionError,
    parse_inherit,
    resolve_inherit,
)
from harness.evolve_loop.skill_generator import REGISTRY_PATH
from harness.orchestrator.hidden_body import tokenize

logger = logging.getLogger("harness.orchestrator.agent_dispatcher")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SIMILARITY_THRESHOLD = 0.70  # 70% match to load skill

#: Rol con el que el dispatcher registra el uso de tokens (FR-2, ADR-0103).
DISPATCH_TELEMETRY_ROLE = "agent_dispatch"

#: Tokens de salida fijos por dispatch (una decision de despacho).
DISPATCH_OUTPUT_TOKENS = 1

#: Similitud de un match del registry YAML curado (keyword = senal fuerte).
_YAML_MATCH_SIMILARITY = 0.80

#: Env que habilita la inyeccion de la herencia (`inherit:`) en el runtime.
#: Default OFF para no inflar el contexto (TKN-safe).
ENV_INHERIT_INJECT = "SWARMIND_SKILL_INHERIT_INJECT"

#: Valores (case-insensitive) que activan la inyeccion de herencia.
_INHERIT_TRUTHY = frozenset({"1", "true", "yes", "on"})

#: Raiz contra la que se resuelven las rutas de `inherit:` (frontmatter).
_OPENCODE_BASE_DIR = Path(".opencode")

#: Marcador que separa el contenido del skill de su herencia anexada.
_INHERIT_SEPARATOR = "\n\n<!-- SWARMIND:SKILL-INHERIT-BEGIN -->\n"


# ---------------------------------------------------------------------------
# Hard veto (anti-triggers) — Codex #34712 + ThakiCloud Description Budget
# ---------------------------------------------------------------------------
#
# WHAT: los anti-triggers en prosa de la ``description`` ("No usar para X",
# "Evitar Y", "Cuando NO usar", "anti-trigger") los IGNORA el routing implicito;
# el veto NEGATIVO debe vivir en el ROUTER (veto duro). WHY: el matching por
# tokens puede cargar una skill que explicitamente NO aplica a la tarea. WHERE:
# ``AgentDispatcher.find_skill_for_task`` (filtra el candidato ANTES del rank).

#: Anti-triggers en prosa cuyo contexto se inspecciona para vetar un candidato.
NEGATIVE_TRIGGER_RE = re.compile(
    r"(?:Cuando NO usar|No usar|Evitar|NO aplica|anti-trigger|sin )",
    re.IGNORECASE,
)

#: Caracteres de contexto tras el trigger anti-patron que se inspeccionan.
VETO_CONTEXT_CHARS = 60

#: Tokens minimos de interseccion clausula<->tarea para confirmar el veto.
VETO_TOKEN_MATCH = 1


def _skill_description(skill: Any) -> str:
    """Extrae el texto de ``description`` de un candidato de skill.

    WHAT: acepta dicts (``description``/``trigger``/``name``) o strings. WHY: el
    candidato del registry YAML trae ``description`` y el de LanceDB ``trigger``.

    Args:
        skill: Dict de skill o string con la descripcion.

    Returns:
        Texto de la description; ``""`` si no hay campo reconocible.
    """
    if isinstance(skill, str):
        return skill
    if isinstance(skill, dict):
        for key in ("description", "trigger", "name"):
            value = skill.get(key)
            if value:
                return str(value)
    return ""


def hard_veto_score(
    description: str, task_text: str, *,
    veto_context_chars: int = VETO_CONTEXT_CHARS, veto_token_match: int = VETO_TOKEN_MATCH,
) -> float:
    """Puntua si una description veta la tarea por anti-trigger (0.0 = veta).

    Detecta un anti-trigger en la ``description``; si los tokens de la
    clausula siguiente (``veto_context_chars``) intersectan los de la tarea
    (``>= veto_token_match``) devuelve ``0.0``; si no, ``1.0``. Nunca lanza.
    WHAT/WHY/WHERE: excluir candidatos vetados ANTES del rank en find_skill_for_task.

    Args:
        description: Description del candidato (puede ser vacia).
        task_text: Texto de la tarea a rutear.
        veto_context_chars: Caracteres de contexto tras el trigger.
        veto_token_match: Tokens minimos de interseccion para vetar.

    Returns:
        ``0.0`` si la description veta la tarea; ``1.0`` en caso contrario.
    """
    if not description or not task_text:
        return 1.0
    match = NEGATIVE_TRIGGER_RE.search(description)
    if match is None:
        return 1.0
    if _clause_matches_task(
        description, task_text, match.end(), veto_context_chars, veto_token_match
    ):
        return 0.0
    return 1.0


def _clause_matches_task(
    description: str, task_text: str, clause_start: int,
    veto_context_chars: int, veto_token_match: int,
) -> bool:
    """True si los tokens de la clausula tras el trigger intersectan la tarea."""
    context = max(veto_context_chars, 0)
    clause = description[clause_start : clause_start + context]
    clause_tokens = tokenize(clause)
    task_tokens = tokenize(task_text)
    if not clause_tokens or not task_tokens:
        return False
    return len(clause_tokens & task_tokens) >= max(veto_token_match, 1)


def apply_hard_veto(skills_list: list[Any], task_text: str) -> list[Any]:
    """Filtra los candidatos que la tarea activa via anti-trigger.

    WHAT: aplica :func:`hard_veto_score` a cada candidato y conserva solo los que
    NO son vetados (score ``1.0``). WHY: excluir al candidato ANTES del rank
    evita que un anti-trigger en prosa pase desapercibido. WHERE:
    ``AgentDispatcher.find_skill_for_task``.

    Args:
        skills_list: Candidatos (dicts con description/trigger/name, o strings).
        task_text: Texto de la tarea a rutear.

    Returns:
        Lista filtrada en el orden original; vacia si todos fueron vetados.
    """
    return [
        skill
        for skill in skills_list
        if hard_veto_score(_skill_description(skill), task_text) > 0.0
    ]


# ---------------------------------------------------------------------------
# Inheritance helpers (best-effort, nunca lanzan)
# ---------------------------------------------------------------------------


def _inherit_inject_enabled() -> bool:
    """Indica si la inyeccion de herencia esta habilitada por variable de entorno.

    Lee ``SWARMIND_SKILL_INHERIT_INJECT`` y la considera activa solo si vale
    ``1/true/yes/on`` (case-insensitive). Default OFF.

    Returns:
        ``True`` si la env esta en un valor afirmativo; ``False`` en caso contrario.
    """
    raw = os.getenv(ENV_INHERIT_INJECT, "")
    return raw.strip().lower() in _INHERIT_TRUTHY


def _should_inject_inherit(include_inherit: bool | None) -> bool:
    """Resuelve si se debe inyectar la herencia segun flag explicito o env.

    Args:
        include_inherit: ``True``/``False`` fuerzan la decision; ``None`` delega
            en :func:`_inherit_inject_enabled`.

    Returns:
        ``True`` si procede anexar el contenido heredado; ``False`` si no.
    """
    if include_inherit is not None:
        return include_inherit
    return _inherit_inject_enabled()


def _append_inherit(content: str, path: str) -> str:
    """Anexa el contenido de la herencia declarada al del skill (best-effort).

    Args:
        content: Contenido base del skill ya leido.
        path: Ruta del ``SKILL.md`` que declara ``inherit:``.

    Returns:
        ``content`` mas la herencia separada por marcador si resuelve; el
        ``content`` base si no hay herencia o si su resolucion falla.
        Nunca lanza: degrada con ``logger.warning``.

    Raises:
        No aplica: los errores de resolucion se capturan y registran.
    """
    try:
        resolution = resolve_inherit(Path(path), _OPENCODE_BASE_DIR)
    except (CompositionError, OSError, UnicodeError) as exc:
        logger.warning(
            "agent_dispatcher: WHAT: herencia no resuelta para '%s': %s. "
            "WHY: la ruta declarada en 'inherit:' falta o escapa .opencode/. "
            "WHERE: _append_inherit",
            path,
            exc,
        )
        return content
    if not resolution.content.strip():
        return content
    return f"{content}{_INHERIT_SEPARATOR}{resolution.content}"


def _resolve_inherit_meta(path: str) -> tuple[tuple[str, ...], bool]:
    """Resuelve (best-effort) las rutas heredadas declaradas y su integridad.

    Args:
        path: Ruta del ``SKILL.md`` (puede estar vacia o no existir).

    Returns:
        Tupla ``(declared, ok)``: rutas declaradas en ``inherit:`` (``()`` si no
        hay) y ``True`` si todas resuelven; ``False`` si alguna falta, escapa
        ``.opencode/`` o el frontmatter es invalido. Nunca lanza.

    Raises:
        No aplica: fallos de parseo/resolucion se capturan y registran.
    """
    if not path:
        return (), True
    skill_md = Path(path)
    declared = _parse_inherit_safely(skill_md, path)
    if declared is None:
        return (), False
    if not declared:
        return (), True
    return _resolve_declared_inherit(skill_md, declared, path)


def _parse_inherit_safely(skill_md: Path, path: str) -> tuple[str, ...] | None:
    """Parsea inherit del SKILL.md; None si falla (loguea warning)."""
    try:
        declared = parse_inherit(skill_md)
    except (CompositionError, OSError, UnicodeError) as exc:
        logger.warning(
            "agent_dispatcher: WHAT: no se pudo parsear 'inherit:' en '%s': %s. "
            "WHERE: _resolve_inherit_meta",
            path,
            exc,
        )
        return None
    return declared


def _resolve_declared_inherit(
    skill_md: Path, declared: tuple[str, ...], path: str
) -> tuple[tuple[str, ...], bool]:
    """Resuelve la herencia declarada; (declared, False) si falla."""
    try:
        resolution = resolve_inherit(skill_md, _OPENCODE_BASE_DIR)
    except (CompositionError, OSError, UnicodeError) as exc:
        logger.warning(
            "agent_dispatcher: WHAT: herencia declarada no resuelve en '%s': %s. "
            "WHY: artefacto heredado ausente o path traversal. "
            "WHERE: _resolve_inherit_meta",
            path,
            exc,
        )
        return declared, False
    return resolution.declared, True


def _resolve_skill_path_by_name(name: str) -> str:
    """Resuelve la ruta de un skill curado por nombre (fallback de ``path``).

    WHAT: busca ``.opencode/skills/<name>/SKILL.md`` y, como respaldo, un glob
    ``**/<name>/SKILL.md`` bajo la raiz de skills. WHY: el registry curado puede
    no declarar ``path``; sin resolver, el ``content`` del skill quedaba vacio.
    WHERE: ``AgentDispatcher.find_skill_for_task``.

    Args:
        name: Nombre del skill (p. ej. ``"security-audit"``).

    Returns:
        Ruta existente (str) o ``""`` si no se encuentra.
    """
    if not name:
        return ""
    skills_root = Path(REGISTRY_PATH).parent
    direct = skills_root / name / "SKILL.md"
    if direct.exists():
        return str(direct)
    for found in skills_root.glob(f"**/{name}/SKILL.md"):
        if found.exists():
            return str(found)
    return ""
