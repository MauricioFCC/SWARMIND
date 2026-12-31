"""Tipos, keywords y carga de configuracion de ``OllamaTierRouter``.

Submodulo de ``ollama_tiers.py`` (SP-18): enums, specs, heuristicas de
clasificacion y helpers de parseo YAML. La fachada re-exporta la API.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Any

try:
    from harness.model_router.ollama_client import (
        DEFAULT_KEEP_ALIVE as DEFAULT_KEEP_ALIVE,  # noqa: PLC0414
    )
    from harness.model_router.ollama_client import (
        OllamaClient as OllamaClient,  # noqa: PLC0414
    )
except ImportError as _import_err:
    # WHAT: no se pudo importar harness.model_router.ollama_client.
    # WHY: lo crea un agente paralelo; este módulo no puede depender del orden
    #      de aterrizaje y debe poder importarse sin red.
    # WHERE: import en ollama_tiers.py — fallback transitorio (stub sin red).
    logging.getLogger(__name__).warning(
        "WHAT: ollama_client no importable. WHY: %s. "
        "WHERE: import en ollama_tiers.py — usando fallback transitorio.",
        _import_err,
    )

    DEFAULT_KEEP_ALIVE = "0"

    class OllamaClient:  # type: ignore[no-redef]
        """Stub transitorio de OllamaClient (API mínima, sin red).

        Solo existe mientras el agente paralelo no aterrice
        harness/model_router/ollama_client.py; reporta Ollama como no
        disponible (degradación a cloud). Cualquier otro uso falla explícito.
        """

        def is_available(self) -> bool:
            """Ollama se considera no disponible sin el cliente real."""
            return False

        def __getattr__(self, name: str) -> Any:
            raise NotImplementedError(
                f"WHAT: stub de OllamaClient sin método '{name}'. "
                f"WHY: ollama_client.py aún no está disponible. "
                f"WHERE: __getattr__ del stub en ollama_tiers.py."
            )



class CapabilityTier(str, Enum):
    """Nivel de capacidad del modelo local (patrón del usuario)."""

    FAST = "fast"  # 🟢 borradores, tareas simples, formateo
    QUALITY = "quality"  # 🔵 calidad de texto, resúmenes, redacción
    EMBEDDING = "embedding"  # 🟣 RAG, búsqueda semántica
    VISION = "vision"  # 🟡 leer imágenes, alt-text
    CODING = "coding"  # 🟠 implementar, refactorizar, debuggear, tests


@dataclass(frozen=True)
class OllamaTierSpec:
    """Especificación de un tier: modelo Ollama, keep_alive y auto_pull."""

    tier: CapabilityTier
    model: str  # nombre del modelo en Ollama (ej. "llama3.2:3b")
    keep_alive: str = DEFAULT_KEEP_ALIVE  # importa de ollama_client
    auto_pull: bool = True  # si falta, intentar `ollama pull`


# Keywords por tier (heurística sin LLM, case-insensitive). Orden de evaluación
# fijo: EMBEDDING -> VISION -> CODING -> QUALITY -> FAST (FAST es el default).
# CODING va antes que QUALITY: "write a pytest test" contiene "write"
# (quality) pero es codigo — gana la keyword especifica de codigo.
_EMBEDDING_KEYWORDS: frozenset[str] = frozenset({
    "rag", "search", "retriev", "embed", "busc", "index",
})
_VISION_KEYWORDS: frozenset[str] = frozenset({
    "image", "imagen", "alt-text", "ocr", "figure", "diagrama", "screenshot", "photo",
})
_QUALITY_KEYWORDS: frozenset[str] = frozenset({
    "draft", "redact", "write", "summary", "resum", "essay", "prose", "copy", "quality",
})
# NOTA: matching por substring (keyword in task.lower()). Las keywords de
# CODING evitan fragmentos ambiguos: sin "test"/"script"/"api" sueltos
# (colisionan con "latest", "description", "rapid"); se usan formas con
# espacio ("class "), compuestos ("pytest", "unittest") o verbos de código.
_CODING_KEYWORDS: frozenset[str] = frozenset({
    "codigo", "código", "implement", "refactor", "debug", "function",
    "funcion", "función", "class ", "clase", "method", "metodo", "método",
    "bug", "fix", "pytest", "unittest", "tdd", "endpoint", "sql", "query",
    "commit", "python",
})

_TIER_KEYWORDS: dict[CapabilityTier, frozenset[str]] = {
    CapabilityTier.EMBEDDING: _EMBEDDING_KEYWORDS,
    CapabilityTier.VISION: _VISION_KEYWORDS,
    CapabilityTier.CODING: _CODING_KEYWORDS,
    CapabilityTier.QUALITY: _QUALITY_KEYWORDS,
}

# Tareas FRONTIER_ONLY (frontera/slm_router, ADR-0070 gobernanza): si la tarea
# matchea, NO se delega a local (se va cloud). Alineado con FRONTIER_ONLY_TASKS
# de harness.orchestrator.slm_router (planning/synthesis/reasoning/architecture/
# security_audit/code_review). NOTA: "debugging" se EXCLUYE a proposito — ADR-0069
# manda debug→CODING local (modelo coder). Keywords ES/EN sin fragmentos ambiguos.
_FRONTIER_ONLY_KEYWORDS: frozenset[str] = frozenset({
    # design/architecture
    "diseñ", "disen", "architecture", "arquitectura", "hexagonal", "tradeoff",
    # planning
    "planning", "planea", "planificar", "roadmap", "estrategia de migracion",
    "plan the", "migration strategy", "migration plan",
    # synthesis/reasoning
    "sintesis", "synthesis", "razonamiento", "reasoning", "deduce",
    # security_audit / code_review
    "security audit", "auditoria de seguridad", "code review", "revisar codigo",
})


def is_frontier_only(task: str) -> bool:
    """Detecta si una tarea requiere modelo frontier (no delegar a local).

    Args:
        task: Descripcion de la tarea (case-insensitive).

    Returns:
        True si la tarea matchea FRONTIER_ONLY (diseño/arquitectura/planning/
        síntesis/razonamiento/security audit/code review). "debugging" NO
        matchea (ADR-0069: debug va a CODING local).
    """
    task_lower = task.lower()
    return any(kw in task_lower for kw in _FRONTIER_ONLY_KEYWORDS)

# Modelos por defecto por tier (flota 2026-10-01, nombres canonicos hf.co;
# cada blob un solo nombre, sin alias locales: el repo se pushea a GitHub.
# Configurables via YAML .opencode/config/ollama_models.yaml).
_DEFAULT_TIER_MODELS: dict[CapabilityTier, str] = {
    CapabilityTier.FAST: "hf.co/unsloth/Qwen3.5-4B-GGUF:UD-Q4_K_XL",
    CapabilityTier.QUALITY: "hf.co/bartowski/MiMo-V2.6-Distill-Qwen-9B-GGUF:IQ4_XS",
    CapabilityTier.EMBEDDING: "qwen3-embedding:0.6b",
    CapabilityTier.VISION: "qwen3-vl:4b",
    CapabilityTier.CODING: "mannix/JackOD-9B-Coder:IQ4_XS",
}


def _default_specs() -> dict[CapabilityTier, OllamaTierSpec]:
    """Construye las specs por defecto (modelos del usuario).

    Returns:
        Dict con un OllamaTierSpec por CapabilityTier: modelo de
        _DEFAULT_TIER_MODELS, keep_alive=DEFAULT_KEEP_ALIVE, auto_pull=True.
    """
    return {
        tier: OllamaTierSpec(tier=tier, model=model)
        for tier, model in _DEFAULT_TIER_MODELS.items()
    }


def _as_bool(value: object, default: bool) -> bool:
    """Coacciona un valor YAML a bool, con fallback al default si no es bool.

    Args:
        value: Valor leído del YAML (bool nativo, str "true"/"false", etc.).
        default: Valor a usar si `value` no es un bool nativo de YAML.

    Returns:
        `value` si es bool; si no, `default`.
    """
    return value if isinstance(value, bool) else default


def _ollama_config(raw: object) -> dict[str, Any]:
    """Extrae la config 'ollama' de la raíz del YAML validando tipos.

    Soporta dos formatos (retorna config normalizada con claves opcionales
    base_url/timeout/tiers):
    1. Anidado (config del repo): {'ollama': {base_url, timeout, tiers}}.
    2. Plano (test-writer): claves de tier en la raíz, ej. {fast: {...}}.

    Args:
        raw: Raíz del documento YAML (resultado de yaml.safe_load).

    Returns:
        Dict de config normalizado; {} si no hay bloque 'ollama' ni tiers.

    Raises:
        TypeError: si la raíz no es dict o 'ollama' no es dict.
    """
    if not isinstance(raw, dict):
        raise _config_type_error(
            "raíz del YAML no es dict",
            "se esperaba {'ollama': {...}} o claves de tier planas",
        )
    if "ollama" in raw:
        return _nested_ollama_config(raw["ollama"])
    if any(tier.value in raw for tier in CapabilityTier):
        return {"tiers": raw}
    return {}


def _config_type_error(what: str, why: str) -> TypeError:
    """Construye un TypeError accionable para la config de tiers.

    Args:
        what: Descripción del fallo.
        why: Motivo esperado.

    Returns:
        TypeError con el WHERE de ``_ollama_config``.
    """
    return TypeError(
        f"WHAT: {what}. WHY: {why}. WHERE: _ollama_config en ollama_tiers.py."
    )


def _nested_ollama_config(ollama_cfg: object) -> dict[str, Any]:
    """Valida que el bloque ``ollama`` sea dict.

    Args:
        ollama_cfg: Valor crudo de ``raw["ollama"]``.

    Returns:
        El bloque ``ollama`` como dict.

    Raises:
        TypeError: Si el bloque no es dict.
    """
    if not isinstance(ollama_cfg, dict):
        raise _config_type_error(
            "bloque 'ollama' no es dict",
            "se esperaba 'ollama: {base_url, timeout, tiers}'",
        )
    return ollama_cfg


def _client_from_yaml(ollama_cfg: dict[str, Any]) -> OllamaClient:
    """Crea OllamaClient con base_url/timeout del YAML (defaults si ausentes).

    Args:
        ollama_cfg: Bloque 'ollama' del YAML.

    Returns:
        OllamaClient configurado; el default si el YAML no trae overrides.
    """
    kwargs: dict[str, Any] = {}
    base_url = ollama_cfg.get("base_url")
    if isinstance(base_url, str) and base_url:
        kwargs["base_url"] = base_url
    timeout = ollama_cfg.get("timeout")
    if isinstance(timeout, (int, float)) and not isinstance(timeout, bool) and timeout > 0:
        kwargs["timeout"] = timeout
    if kwargs:
        return OllamaClient(**kwargs)
    return OllamaClient()


def _specs_from_yaml(ollama_cfg: dict[str, Any]) -> dict[CapabilityTier, OllamaTierSpec]:
    """Construye specs por tier desde el bloque 'tiers' del YAML.

    Los tiers ausentes o mal formados conservan el default.

    Args:
        ollama_cfg: Bloque 'ollama' del YAML.

    Returns:
        Dict tier -> OllamaTierSpec (defaults + overrides del YAML).
    """
    specs = _default_specs()
    tiers_cfg = ollama_cfg.get("tiers")
    if not isinstance(tiers_cfg, dict):
        return specs
    # CapabilityTier(str, Enum) ES iterable (un Enum itera sus miembros);
    # CodeQL infiere el subtipo str y emite un falso positivo.
    # codeql[py/non-iterable-in-for-loop]
    for tier in CapabilityTier:
        entry = tiers_cfg.get(tier.value)
        if not isinstance(entry, dict):
            continue
        current = specs[tier]
        specs[tier] = OllamaTierSpec(
            tier=tier,
            model=str(entry.get("model", current.model)),
            keep_alive=str(entry.get("keep_alive", current.keep_alive)),
            auto_pull=_as_bool(entry.get("auto_pull", current.auto_pull), current.auto_pull),
        )
    return specs
