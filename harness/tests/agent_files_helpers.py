"""Helpers de validacion de archivos de agentes .md para tests."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
AGENTS_DIR = PROJECT_ROOT / ".opencode" / "agents"

REQUIRED_FIELDS = {"name", "domain", "triggers", "capabilities", "aliases", "description"}
SIMPLE_AGENTS = {"evolve-analyzer", "evolve-engineer", "evolve-researcher"}
VALID_DOMAINS = {
    "universal",
    "research",
    "quality",
    "architecture",
    "devops",
    "data",
    "security",
    "self-improvement",
}


def _get_agent_files() -> list[Path]:
    """Retorna lista de archivos .md de agentes (excluye .min.md).

    Returns:
        Lista de Paths a archivos de agente.
    """
    files = []
    for f in AGENTS_DIR.glob("*.md"):
        if f.name.endswith(".min.md") or f.name == ".gitkeep":
            continue
        files.append(f)
    return sorted(files)


def _parse_frontmatter(filepath: Path) -> dict[str, Any] | None:
    """Extrae y parsea el frontmatter YAML de un archivo de agente.

    Args:
        filepath: Ruta al archivo .md del agente.

    Returns:
        Dict con el frontmatter parseado, o None si no tiene frontmatter valido.

    Raises:
        yaml.YAMLError: Si el YAML del frontmatter es invalido.
    """
    content = filepath.read_text(encoding="utf-8")
    if not content.startswith("---"):
        return None
    second_delim = content.find("---", 3)
    if second_delim == -1:
        return None
    yaml_content = content[3:second_delim]
    return yaml.safe_load(yaml_content)


def _validate_required_fields(
    result: dict[str, Any], frontmatter: dict[str, Any], is_simple: bool
) -> None:
    """Verifica campos obligatorios presentes y no vacios en el frontmatter."""
    required = REQUIRED_FIELDS if not is_simple else {"name"}
    for field in required:
        if field not in frontmatter:
            result["valido"] = False
            result["errores"].append(f"Campo obligatorio faltante: '{field}'")
    for field in ["name", "domain"]:
        if field in frontmatter and not frontmatter[field]:
            result["valido"] = False
            result["errores"].append(f"Campo '{field}' esta vacio")


def _validate_domain(result: dict[str, Any], frontmatter: dict[str, Any]) -> None:
    """Verifica que el dominio, si existe, pertenezca a VALID_DOMAINS."""
    domain = frontmatter.get("domain", "")
    if domain and domain not in VALID_DOMAINS:
        result["advertencias"].append(
            f"Dominio '{domain}' no esta en dominios conocidos: {sorted(VALID_DOMAINS)}",
        )


def _validate_list_field(
    result: dict[str, Any], frontmatter: dict[str, Any], field: str
) -> None:
    """Verifica que un campo de lista sea lista y advierte si esta vacio."""
    value = frontmatter.get(field, [])
    if not isinstance(value, list):
        result["valido"] = False
        result["errores"].append(f"'{field}' debe ser una lista")
    elif len(value) == 0:
        result["advertencias"].append(f"'{field}' esta vacio")


def _validate_description(result: dict[str, Any], frontmatter: dict[str, Any]) -> None:
    """Verifica que description sea un string no vacio."""
    description = frontmatter.get("description", "")
    if not description or not isinstance(description, str):
        result["valido"] = False
        result["errores"].append("'description' debe ser un string no vacio")


def _validate_agent_file(filepath: Path) -> dict[str, Any]:
    """Valida un archivo de agente y retorna dict con valido/errores/advertencias."""
    result: dict[str, Any] = {
        "valido": True,
        "errores": [],
        "advertencias": [],
        "frontmatter": None,
    }
    try:
        frontmatter = _parse_frontmatter(filepath)
    except yaml.YAMLError as e:
        result["valido"] = False
        result["errores"].append(f"Error parseando YAML: {e}")
        return result
    if frontmatter is None:
        result["valido"] = False
        result["errores"].append("No tiene frontmatter YAML (debe empezar con ---)")
        return result
    result["frontmatter"] = frontmatter
    is_simple = frontmatter.get("name", "") in SIMPLE_AGENTS
    _validate_required_fields(result, frontmatter, is_simple)
    _validate_domain(result, frontmatter)
    for field in ("triggers", "capabilities", "aliases"):
        _validate_list_field(result, frontmatter, field)
    _validate_description(result, frontmatter)
    return result


def _assert_new_agent_required_fields(
    frontmatter: dict[str, Any], agent_name: str
) -> None:
    """Verifica name, triggers, capabilities y aliases de un agente nuevo."""
    assert frontmatter.get("name") == agent_name, (
        f"El campo 'name' debe ser '{agent_name}', "
        f"pero es '{frontmatter.get('name')}'"
    )
    triggers: list = frontmatter.get("triggers", [])
    assert isinstance(triggers, list), "'triggers' debe ser una lista"
    capabilities: list = frontmatter.get("capabilities", [])
    assert isinstance(capabilities, list)
    assert len(capabilities) > 0, f"'capabilities' vacio en {agent_name}"
    aliases: list = frontmatter.get("aliases", [])
    assert isinstance(aliases, list)
    assert any(
        agent_name in alias for alias in aliases
    ), f"'aliases' debe contener '{agent_name}', tiene {aliases}"
