"""Agent Discovery parsing — frontmatter YAML e inferencia de perfiles.

Extraccion mecanica del modulo original
``harness/orchestrator/agent_discovery.py`` (sin cambios de logica
ni firmas): resolucion de ruta, parseo de frontmatter y inferencia
de campos desde filename y contenido.
"""
from __future__ import annotations

import functools
import logging
import re
from pathlib import Path
from typing import Any

from .keywords import _CAPABILITY_KEYWORDS, _DOMAIN_KEYWORDS

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Path resolution
# ---------------------------------------------------------------------------

def _get_agents_dir() -> Path:
    """Resuelve la ruta a .opencode/agents/ desde la ubicacion de este archivo."""
    # Este archivo esta en harness/orchestrator/agent_discovery/
    base = Path(__file__).resolve().parent.parent.parent.parent
    agents_dir = base / ".opencode" / "agents"
    if agents_dir.exists():
        return agents_dir
    # Fallback: buscar desde cwd
    cwd_agents = Path.cwd() / ".opencode" / "agents"
    if cwd_agents.exists():
        return cwd_agents
    return agents_dir


# ---------------------------------------------------------------------------
# Frontmatter parsing (YAML)
# ---------------------------------------------------------------------------

def _try_import_yaml():
    """Lazy import of yaml; returns module or None."""
    try:
        import yaml  # type: ignore
        return yaml
    except ImportError as exc:
        logger.debug(
            "agent_discovery: WHAT=yaml no disponible; WHY=%s; "
            "WHERE=_try_import_yaml",
            exc,
        )
        return None


def _extract_frontmatter(content_stripped: str) -> str | None:
    """Extrae la cadena YAML entre los delimitadores ---, o None si falta."""
    if not content_stripped.startswith("---"):
        return None
    # Encontrar el --- de cierre
    end_idx = content_stripped.find("---", 3)
    if end_idx == -1:
        return None
    return content_stripped[3:end_idx]


def _load_yaml_frontmatter(
    yaml_str: str, filename: str
) -> dict[str, Any] | None:
    """Carga YAML con PyYAML opcional; warning y None si falla o no es dict."""
    yaml_module = _try_import_yaml()
    if yaml_module is None:
        return None
    try:
        fm = yaml_module.safe_load(yaml_str)
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "agent_discovery: WHAT=frontmatter YAML invalido; WHY=%s; "
            "WHERE=_parse_frontmatter; archivo=%s",
            exc,
            filename,
        )
        return None
    if not isinstance(fm, dict):
        return None
    return fm


@functools.lru_cache(maxsize=128)
def _parse_frontmatter(content: str, filename: str) -> dict[str, Any] | None:
    """
    Parsea frontmatter YAML entre marcadores ---.

    Si no hay frontmatter o falla el parseo, retorna None.

    Cacheado por (content, filename) — cada archivo se parsea una sola vez.
    """
    content_stripped = content.lstrip()
    yaml_str = _extract_frontmatter(content_stripped)
    if yaml_str is None:
        return None
    fm = _load_yaml_frontmatter(yaml_str, filename)
    if fm is None:
        return None

    return {
        "name": str(fm.get("name", filename)),
        "domain": str(fm.get("domain", "universal")),
        "triggers": list(fm.get("triggers", []) or []),
        "capabilities": list(fm.get("capabilities", []) or []),
        "aliases": list(fm.get("aliases", []) or []),
        "description": str(fm.get("description", "")),
        "role": str(fm.get("role", "")),
    }


# ---------------------------------------------------------------------------
# Inference from file content (when no frontmatter)
# ---------------------------------------------------------------------------

_INFERRED_ALIASES: dict[str, str] = {
    "project-manager": "pm",
    "software-engineer": "swe",
    "security-engineer": "sec",
    "data-architect": "data",
    "devops-sre": "devops",
    "frontend-engineer": "frontend",
    "mobile-engineer": "mobile",
    "ai-engineer": "ai",
    "quality-gate": "qa",
    "documentation-specialist": "docs",
    "requirements-analyst": "ra",
    "enterprise-architect": "architect",
    "quant-developer": "quant",
    "quant-scientist": "scientist",
    "risk-manager": "risk",
    "trading-operations": "ops",
    "context-engineer": "context",
    "tool-mcp-engineer": "mcp",
    "evolve-researcher": "evolve",
    "evolve-engineer": "evolve",
    "evolve-analyzer": "evolve",
}


def _infer_domain(content_lower: str) -> str:
    """Infiere dominio por keywords de contenido (gana el de mas matches)."""
    domain = "universal"
    max_matches = 0
    for keywords, dom in _DOMAIN_KEYWORDS:
        matches = sum(1 for kw in keywords if kw in content_lower)
        if matches > max_matches:
            max_matches = matches
            domain = dom
    return domain


def _infer_triggers(content: str) -> list[str]:
    """Infiere triggers desde menciones @rol, !comandos y patrones de texto."""
    triggers: list[str] = []
    trigger_patterns = [
        r"@(\w[\w-]*)",           # @rol mentions
        r"!(\w[\w-]*)",           # !comandos
        r"(?:cuando|when|trigger)\s*(?:\:|on)\s*(.+?)[\n\.]",
    ]
    for pattern in trigger_patterns:
        for match in re.finditer(pattern, content):
            triggers.append(match.group(1).strip())
    return triggers


def _infer_capabilities(content_lower: str) -> list[str]:
    """Infiere capacidades unicas segun keywords de contenido."""
    capabilities: list[str] = []
    seen_caps: set = set()
    for pattern, cap in _CAPABILITY_KEYWORDS:
        if re.search(pattern, content_lower) and cap not in seen_caps:
            capabilities.append(cap)
            seen_caps.add(cap)
    return capabilities


def _infer_description(content: str) -> str:
    """Infiere descripcion: primera linea util tras el titulo, max 120 chars."""
    description = ""
    for line in content.split("\n"):
        line = line.strip()
        if line and not line.startswith("#") and not line.startswith("---") and not line.startswith("!"):
            description = line[:120]
            break
    return description


def _infer_from_content(filename_stem: str, content: str) -> dict[str, Any]:
    """
    Infiere nombre, dominio, triggers y capacidades desde el filename y contenido.

    Args:
        filename_stem: Nombre del archivo sin extension (e.g., "software-engineer")
        content: Contenido completo del archivo .md

    Returns:
        Dict con campos name, domain, triggers, capabilities, aliases, description
    """
    name = filename_stem
    content_lower = content.lower()
    domain = _infer_domain(content_lower)
    triggers = _infer_triggers(content)
    capabilities = _infer_capabilities(content_lower)
    # Inferir alias: primera palabra del filename sin guiones
    aliases = [_INFERRED_ALIASES.get(name, name.split("-")[0])]
    description = _infer_description(content)

    return {
        "name": name,
        "domain": domain,
        "triggers": triggers[:10],  # limitar a 10
        "capabilities": capabilities[:10],
        "aliases": aliases,
        "description": description,
    }


# ---------------------------------------------------------------------------
# Agent profile parsing
# ---------------------------------------------------------------------------

def _read_profile_content(md_file: Path) -> str | None:
    """Lee el .agent.min.md precompilado si existe, o el .md original."""
    # Prefer pre-compiled agent prompt (.agent.min.md) si existe
    compiled_path = md_file.with_suffix(".agent.min.md")
    source_path = compiled_path if compiled_path.exists() else md_file
    try:
        return source_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        logger.warning(
            "agent_discovery: WHAT=no se pudo leer perfil; WHY=%s; "
            "WHERE=parse_agent_profile; archivo=%s",
            exc,
            source_path,
        )
        return None


def _merge_inferred_fields(
    agent: dict[str, Any], inferred: dict[str, Any]
) -> None:
    """Completa campos faltantes del frontmatter con los inferidos."""
    for key in ("triggers", "capabilities", "aliases", "domain"):
        if not agent.get(key) and inferred.get(key):
            agent[key] = inferred[key]
    # Si falta description, usar la inferida
    if not agent.get("description") and inferred.get("description"):
        agent["description"] = inferred["description"]


def parse_agent_profile(md_file: Path) -> dict[str, Any] | None:
    """
    Parsea un archivo .md de agente y extrae su perfil.

    Primero intenta leer el perfil pre-compilado (.agent.min.md) si existe,
    que ahorra ~40-60% de tokens. Si no, lee el archivo .md completo.
    Luego parsea frontmatter YAML; si no existe, infiere desde filename y contenido.

    Args:
        md_file: Ruta al archivo .md del agente

    Returns:
        Dict con name, domain, triggers, capabilities, aliases, description
        o None si el archivo no es un perfil valido.
    """
    if not md_file.exists() or md_file.suffix.lower() != ".md":
        return None
    content = _read_profile_content(md_file)
    if content is None:
        return None
    filename_stem = md_file.stem
    # 1. Intentar parsear frontmatter YAML
    agent = _parse_frontmatter(content, filename_stem)
    # 2. Inferir desde filename y contenido (campos faltantes)
    inferred = _infer_from_content(filename_stem, content)
    if agent:
        _merge_inferred_fields(agent, inferred)
        return agent
    return inferred
