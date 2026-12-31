"""Constantes, triggers y saneo de mensajes de ``delegation_engine``.

WHAT: diccionarios de triggers, negacion, saneo y carga de reglas YAML.
WHY: separar datos/helpers puros de la fachada ``DelegationEngine`` (SP-18).
WHERE: importado por ``delegation_engine``.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from harness.orchestrator.prompt_sanitizer import sanitize_task

#: Prefijos que suplantan un rol del sistema (misma semantica que
#: ``prompt_sanitizer._ROLE_LINE_RE``).
_ROLE_PREFIXES: tuple[str, ...] = ("system:", "assistant:", "developer:", "tool:")

#: Patrones multipalabra por agente (peso = len(patron) * 2).
_PHRASE_TRIGGERS: dict[str, tuple[str, ...]] = {
    "evolve": (
        "!evolve", "asi-evolve", "self-improve", "auto-improve",
        "skill improvement", "cognition store", "evolve loop",
        "mejora continua", "auto-mejora", "mejora el sistema",
        "mejora el rendimiento", "optimiza el skill",
    ),
    "scientist": (
        "research paper", "scientific paper", "literature review",
        "machine learning", "deep learning", "train model",
        "experiment design", "statistical validation",
        "causal inference", "system design",
        "investigacion", "investiga", "experimento",
        "patrones de diseno", "patron de diseno",
        "analisis de datos", "arquitectura del sistema",
        "arquitectura hexagonal", "trade-off",
        "algorithm design", "survey paper", "capacity planning",
        "papers sobre", "articulos sobre", "investiga papers",
    ),
    "guardian": (
        "security audit", "threat model", "code review",
        "quality gate", "mutation test", "adversarial test",
        "performance test", "load test", "fuzz test",
        "hardening", "compliance", "observability",
        "documentacion tecnica", "technical writing",
        "auditoria de seguridad", "audita la seguridad",
        "pruebas de rendimiento", "cobertura de tests",
        "revision de codigo", "haz una auditoria",
    ),
    "builder": (
        "implementa una", "crea un modulo", "crea un frontend",
        "desarrolla un", "implementa una api", "rest api",
        "graphql api", "microservicio", "microservice",
        "database schema", "deploy service",
        "docker container", "kubernetes deployment",
        "trading strategy", "market making",
        "cli tool", "api endpoint", "funcion de ordenamiento",
        "modulo de autenticacion", "api rest",
    ),
}

#: Palabras individuales por agente (frontera de palabra, peso = len(w)).
_WORD_TRIGGERS: dict[str, tuple[str, ...]] = {
    "builder": (
        "implement", "create", "build", "code", "api",
        "rust", "golang", "python", "frontend", "backend",
        "database", "docker", "deploy", "app",
        "endpoint", "rest", "microservicio", "servicio",
    ),
    "scientist": (
        "research", "paper", "architecture", "pattern",
        "study", "survey", "analyse", "investiga",
    ),
}

#: Palabras de guardian con match por token (peso = len(w)).
_GUARDIAN_SPLIT_WORDS: tuple[str, ...] = (
    "testing", "security", "audit", "risk", "documentation",
    "hardening", "coverage", "seguridad", "auditoria",
    "calidad", "documentacion", "pruebas", "cobertura",
)


def _is_whole_word(text: str, word: str) -> bool:
    """Indica si ``word`` aparece como palabra completa en ``text``.

    Args:
        text: Texto donde buscar (normalmente en minusculas).
        word: Palabra a buscar.

    Returns:
        True si ``word`` aparece delimitada por espacios.
    """
    return " " + word + " " in " " + text + " "


#: Negacion seguida de hasta 5 palabras antes del trigger.
_NEGATION_RE = re.compile(r"\b(no|sin|nunca|ni)\b(?:\s+\w+){0,5}\s+$")


def _is_negated(text: str, word: str) -> bool:
    """True si la primera aparicion de ``word`` esta negada cerca.

    Args:
        text: Texto normalizado.
        word: Trigger a comprobar.

    Returns:
        True si hay una negacion en las 5 palabras previas.
    """
    match = re.search(rf"\b{re.escape(word)}\b", text)
    return bool(match and _NEGATION_RE.search(text[: match.start()]))


def _strip_role_lines(text: str) -> str:
    """Elimina lineas que suplantan un rol del sistema preservando el resto.

    Args:
        text: Texto crudo.

    Returns:
        Texto sin las lineas que empiezan con un rol del sistema.
    """
    kept = [
        line
        for line in text.splitlines()
        if not line.lstrip().lower().startswith(_ROLE_PREFIXES)
    ]
    return "\n".join(kept).strip()


def _sanitize_message(message: str) -> str:
    """Sanea inyeccion de prompt preservando la tarea legitima.

    Aplica ``sanitize_task`` (elimina lineas de rol del sistema y frases de
    override). Si el sanea agresivo vacia un mensaje no vacio (frase de
    override embebida en la misma linea que la tarea), cae a un sanea
    conservador que solo elimina lineas de rol, de modo que la tarea de la
    linea no se pierda.

    Args:
        message: Mensaje crudo del usuario.

    Returns:
        Mensaje saneado (puede ser "" si todo era inyeccion).
    """
    clean = sanitize_task(message)
    if clean or not message.strip():
        return clean
    return _strip_role_lines(message)


def _task_id(message: str) -> str:
    """Calcula un id estable del mensaje para trazabilidad.

    Args:
        message: Mensaje original del usuario.

    Returns:
        Hash sha256 truncado a 16 caracteres hex.
    """
    return hashlib.sha256(message.encode("utf-8")).hexdigest()[:16]


try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False


def _find_routing_rules_path() -> str:
    base = Path(__file__).resolve().parent.parent.parent
    candidate = base / ".opencode" / "config" / "routing_rules.yaml"
    if candidate.is_file():
        return str(candidate)
    return ""


def _load_yaml_rules(path: str) -> dict[str, Any]:
    if not HAS_YAML:
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return data
    except (FileNotFoundError, yaml.YAMLError):
        return {}
