"""Constantes y helpers puros de AgentBuilder/AgentPruner.

WHAT: umbrales, render de perfiles y resumen de uso sin estado.
WHY: reducir la fachada ``agent_builder`` a <=500 lineas sin cambiar conducta.
WHERE: importado por ``agent_builder`` y sus mixins.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, cast

import yaml

logger = logging.getLogger("harness.evolve_loop.agent_builder")

AUTO_AGENTS_DIR = Path(__file__).resolve().parent.parent.parent / ".opencode" / "agents" / "auto"
COGNITION_COLLECTION = "asi_cognition_store"
AGENT_WORKSPACE_COLLECTION = "agent_workspace_logs"

# Thresholds
EMBEDDING_DIM = 384
MIN_SUCCESSFUL_TASKS = 3       # minimas tareas exitosas para crear agente
MIN_AVG_SCORE = 0.6            # puntuacion minima promedio
MAX_AGENT_AGE_DAYS = 30        # dias sin uso antes de prunear
SCORE_WINDOW_DAYS = 7          # ventana para calcular puntuacion

def _is_outside_window(created_at: str) -> bool:
    """Indica si una leccion quedo fuera de la ventana temporal.

    Args:
        created_at: Fecha ISO 8601 de creacion ("" si no existe).

    Returns:
        True si la leccion es mas antigua que SCORE_WINDOW_DAYS.
    """
    if not created_at:
        return False
    try:
        created = datetime.fromisoformat(created_at)
        return datetime.now(UTC) - created > timedelta(days=SCORE_WINDOW_DAYS)
    except (ValueError, TypeError):
        return False


def _time_since_last_use(last_used: str) -> timedelta | None:
    """Calcula el tiempo transcurrido desde el ultimo uso de un agente.

    Args:
        last_used: Fecha ISO 8601 del ultimo uso.

    Returns:
        timedelta transcurrido, o None si la fecha no es parseable.
    """
    try:
        last = datetime.fromisoformat(last_used)
        return datetime.now(UTC) - last
    except (ValueError, TypeError) as exc:
        logger.debug(
            "agent_builder: WHAT=fecha de ultimo uso invalida; WHY=%s; "
            "WHERE=_time_since_last_use",
            exc,
        )
        return None


def _extract_tags_and_triggers(
    lessons: list[dict[str, Any]], domain: str
) -> tuple[list[str], list[str]]:
    """Extrae capacidades y triggers a partir de las lecciones.

    Args:
        lessons: Lecciones del dominio origen.
        domain: Dominio base, usado como fallback.

    Returns:
        Tupla ``(capabilities, triggers)`` ya ordenadas y truncadas.
    """
    all_tags: set[str] = set()
    all_triggers: set[str] = set()
    for lesson in lessons:
        for tag in lesson.get("tags", []):
            if isinstance(tag, str):
                all_tags.add(tag.lower())
        content = lesson.get("content", "").lower()
        for word in content.split()[:20]:
            word = word.strip(".,!?;:")
            if len(word) > 4:
                all_triggers.add(word)
    capabilities = sorted(all_tags)[:8] if all_tags else ["automation", domain]
    triggers = sorted(all_triggers)[:10] if all_triggers else [domain]
    return capabilities, triggers


def _render_profile_header(
    agent_name: str,
    domain: str,
    capabilities: list[str],
    triggers: list[str],
    description: str,
) -> str:
    """Ensambla el encabezado YAML y el titulo del perfil de agente.

    Args:
        agent_name: Slug del agente.
        domain: Dominio del agente.
        capabilities: Capacidades detectadas.
        triggers: Triggers detectados.
        description: Descripcion legible del agente.

    Returns:
        Encabezado markdown del perfil.
    """
    aliases = agent_name.split("-")[0]
    return (
        "---\n"
        f"name: {agent_name}\n"
        f"domain: {domain}\n"
        f"triggers: {yaml.dump(triggers, default_flow_style=True).strip()}\n"
        f"capabilities: {yaml.dump(capabilities, default_flow_style=True).strip()}\n"
        f"aliases: [{aliases}]\n"
        f"description: {description}\n"
        "---\n\n"
        f"# {agent_name}\n\n"
        f"{description}\n\n"
        "## Capacidades\n\n"
    )


def _render_profile(
    agent_name: str,
    domain: str,
    capabilities: list[str],
    triggers: list[str],
    description: str,
) -> str:
    """Ensambla el contenido markdown completo del perfil de agente.

    Args:
        agent_name: Slug del agente.
        domain: Dominio del agente.
        capabilities: Capacidades detectadas.
        triggers: Triggers detectados.
        description: Descripcion legible del agente.

    Returns:
        Contenido markdown listo para escribir en disco.
    """
    header = _render_profile_header(
        agent_name, domain, capabilities, triggers, description
    )
    capabilities_block = "".join(f"- {cap}\n" for cap in capabilities)
    triggers_block = "".join(f"- {trig}\n" for trig in triggers[:5])
    footer = (
        f"*Generado por AgentBuilder el "
        f"{datetime.now(UTC).strftime('%Y-%m-%d %H:%M:%S UTC')}*\n"
    )
    return (
        header + capabilities_block + "\n## Triggers\n\n"
        + triggers_block + "\n---\n" + footer
    )


def _decode_metadata(entry: dict[str, Any]) -> dict[str, Any]:
    """Decodifica el metadata de un log (puede venir como str JSON).

    Args:
        entry: Resultado crudo del vector store.

    Returns:
        Metadata como diccionario (vacio si no es decodificable).
    """
    meta = entry.get("metadata", {})
    if isinstance(meta, str):
        import json
        try:
            meta = json.loads(meta)
        except (json.JSONDecodeError, TypeError):
            return {}
    return cast(dict[str, Any], meta)


def _summarize_usage(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Resume los logs de uso de un agente.

    Args:
        results: Resultados crudos del vector store.

    Returns:
        Dict con ``last_used``, ``task_count`` y ``avg_score``.
    """
    summary: dict[str, Any] = {
        "last_used": "",
        "task_count": len(results),
        "avg_score": 0.0,
    }
    if not results:
        return summary
    scores: list[float] = []
    last = ""
    for result in results:
        created = _decode_metadata(result).get("created_at", "")
        if created and created > last:
            last = created
        score = result.get("score", 0.0)
        if score > 0:
            scores.append(score)
    summary["last_used"] = last
    if scores:
        summary["avg_score"] = sum(scores) / len(scores)
    return summary
