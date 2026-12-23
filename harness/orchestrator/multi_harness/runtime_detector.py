"""RuntimeDetector — Deteccion automatica del runtime activo.

Detecta automaticamente cual asistente AI esta ejecutando Swarmind
basado en variables de entorno, archivos de configuracion y heurísticas.

Runtimes soportados:
- OpenCode (.opencode/)
- Claude Code (ANTHROPIC_API_KEY + .claude/)
- Codex CLI (CODEX_CLI_SESSION + .codex/)
- Cursor (CURSOR_MODE + .cursor/)
- Gemini CLI (GEMINI_CLI + .gemini/)
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class RuntimeInfo:
    """Informacion completa sobre un runtime detectado.

    Attributes:
        name: Nombre del runtime (opencode, claude, codex, cursor, gemini).
        display_name: Nombre comercial para mostrar al usuario.
        config_dir: Directorio de configuracion relativo a project root.
        env_var: Variable de entorno que seniala su presencia.
        detected: True si el runtime fue detectado en el entorno actual.
        config_path: Ruta absoluta al archivo de configuracion principal.
        version: Version detectada del runtime (si disponible).
    """
    name: str
    display_name: str
    config_dir: str
    env_var: str
    detected: bool = False
    config_path: Path | None = None
    version: str | None = None


# Registro canónico de runtimes (SSOT).
# Orden de prioridad para deteccion: mas especifico primero.
RUNTIME_REGISTRY: list[RuntimeInfo] = [
    RuntimeInfo(
        name="gemini",
        display_name="Gemini CLI",
        config_dir=".gemini",
        env_var="GEMINI_CLI",
    ),
    RuntimeInfo(
        name="cursor",
        display_name="Cursor",
        config_dir=".cursor",
        env_var="CURSOR_MODE",
    ),
    RuntimeInfo(
        name="codex",
        display_name="Codex CLI",
        config_dir=".codex",
        env_var="CODEX_CLI_SESSION",
    ),
    RuntimeInfo(
        name="claude",
        display_name="Claude Code",
        config_dir=".claude",
        env_var="CLAUDE_CODE",
    ),
    RuntimeInfo(
        name="opencode",
        display_name="OpenCode",
        config_dir=".opencode",
        env_var="OPENCODE_AGENT_MD",
    ),
]


def _explicit_runtime(root: Path) -> RuntimeInfo | None:
    """Devuelve el runtime forzado por Swarmind_RUNTIME, o None si no aplica."""
    explicit: str | None = os.environ.get("Swarmind_RUNTIME")
    if not explicit:
        return None
    for rt in RUNTIME_REGISTRY:
        if rt.name == explicit.lower():
            rt.detected = True
            _resolve_config_path(rt, root)
            logger.info("[RuntimeDetector] Override explicito: %s", rt.display_name)
            return rt
    logger.warning("[RuntimeDetector] Swarmind_RUNTIME desconocido: %s", explicit)
    return None


def _api_key_hint(rt: RuntimeInfo) -> bool:
    """Indica si existe API key del proveedor como pista heuristica."""
    if rt.name == "claude":
        return bool(os.environ.get("ANTHROPIC_API_KEY"))
    if rt.name == "codex":
        return bool(os.environ.get("OPENAI_API_KEY"))
    if rt.name == "gemini":
        return bool(os.environ.get("GOOGLE_API_KEY"))
    return False


def detect_runtime(project_root: Path | None = None) -> RuntimeInfo:
    """Detecta automaticamente el runtime activo (env, directorio o API key)."""
    root: Path = project_root or Path.cwd()
    explicit = _explicit_runtime(root)
    if explicit is not None:
        return explicit
    for rt in RUNTIME_REGISTRY:
        has_env: bool = bool(os.environ.get(rt.env_var))
        has_dir: bool = (root / rt.config_dir).is_dir()
        api_key_hint = _api_key_hint(rt)
        if has_env or has_dir or api_key_hint:
            rt.detected = True
            _resolve_config_path(rt, root)
            logger.info(
                "[RuntimeDetector] Detectado: %s (env=%s, dir=%s, key=%s)",
                rt.display_name, has_env, has_dir, api_key_hint,
            )
            return rt
    opencode_rt = RUNTIME_REGISTRY[-1]  # opencode
    if (root / ".opencode").is_dir():
        opencode_rt.detected = True
        _resolve_config_path(opencode_rt, root)
        logger.info("[RuntimeDetector] Fallback a OpenCode (directorio .opencode/ presente)")
    return opencode_rt


def _resolve_config_path(rt: RuntimeInfo, root: Path) -> None:
    """Resuelve la ruta al archivo de configuracion principal del runtime.

    Args:
        rt: RuntimeInfo a actualizar.
        root: Raiz del proyecto donde buscar.
    """
    config_files: dict[str, str] = {
        "opencode": ".opencode/opencode.json",
        "claude": ".claude/settings.json",
        "codex": ".codex/config.toml",
        "cursor": ".cursorrules",
        "gemini": ".gemini/instructions.md",
    }
    cfg: str | None = config_files.get(rt.name)
    if cfg:
        candidate: Path = root / cfg
        if candidate.exists():
            rt.config_path = candidate


def get_detected_runtimes(project_root: Path | None = None) -> list[RuntimeInfo]:
    """Retorna todos los runtimes detectados en el proyecto.

    A diferencia de detect_runtime() que retorna el activo, esta funcion
    escanea todos los runtimes que tienen configuracion presente.

    Args:
        project_root: Raiz del proyecto.

    Returns:
        Lista de RuntimeInfo con detected=True para cada runtime presente.
    """
    root: Path = project_root or Path.cwd()
    detected: list[RuntimeInfo] = []
    for rt in RUNTIME_REGISTRY:
        if (root / rt.config_dir).is_dir():
            rt.detected = True
            _resolve_config_path(rt, root)
            detected.append(rt)
    return detected
