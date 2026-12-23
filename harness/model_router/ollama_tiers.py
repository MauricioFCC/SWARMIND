"""
OllamaTierRouter — Delegación por capacidad a modelos locales (4 tiers + coding).

Enruta tareas a modelos Ollama locales según capacidad, minimizando tokens
cloud (TKN): solo se paga frontier/cloud cuando la tarea lo requiere
(FRONTIER_ONLY_TASKS de harness.orchestrator.slm_router).

Tiers (patrón del usuario, SSOT .opencode/config/ollama_models.yaml):
- 🟢 FAST      (fast):      borradores, tareas simples, extracción, formateo
- 🔵 QUALITY   (quality):   calidad de texto, resúmenes, redacción
- 🟣 EMBEDDING (embedding): RAG, búsqueda semántica (qwen3-embedding:0.6b)
- 🟡 VISION    (vision):    leer imágenes, alt-text (qwen3-vl:4b)
- 🟠 CODING    (coding):    implementar, refactorizar, debuggear, tests

Diseño (integra con el repo sin romper):
- Heurística por keywords sin LLM, igual que ModelRouter (router.py).
- Clasificación por keywords en orden EMBEDDING -> VISION -> CODING -> QUALITY -> FAST.
- Degradación controlada a cloud: si client.is_available() es False, los
  métodos de red devuelven dicts con todo False (nunca lanzan excepción).
- __init__/load_from_yaml NO tocan la red (los tests usan mocks).
- Configurable vía YAML (.opencode/config/ollama_models.yaml) con defaults
  inline si el YAML no existe o un tier falta.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass  # noqa: F401
from enum import Enum  # noqa: F401
from pathlib import Path
from typing import Any  # noqa: F401

import yaml

from harness.model_router.ollama_tiers_config import (  # noqa: F401
    _CODING_KEYWORDS,
    _DEFAULT_TIER_MODELS,
    _EMBEDDING_KEYWORDS,
    _FRONTIER_ONLY_KEYWORDS,
    _QUALITY_KEYWORDS,
    _TIER_KEYWORDS,
    _VISION_KEYWORDS,
    DEFAULT_KEEP_ALIVE,
    CapabilityTier,
    OllamaClient,
    OllamaTierSpec,
    _as_bool,
    _client_from_yaml,
    _default_specs,
    _ollama_config,
    _specs_from_yaml,
    is_frontier_only,
)

logger = logging.getLogger(__name__)

__all__ = ["CapabilityTier", "OllamaTierRouter", "OllamaTierSpec"]

#: Sentinel devuelto cuando el YAML no se pudo leer/parsear.
_YAML_UNREADABLE = object()


def _load_yaml_file(yaml_path: Path) -> object:
    """Lee y parsea el YAML; devuelve sentinel si es ilegible.

    Args:
        yaml_path: Ruta al YAML existente.

    Returns:
        Documento parseado o ``_YAML_UNREADABLE`` si hubo OSError/YAMLError.
    """
    try:
        with yaml_path.open(encoding="utf-8") as fh:
            return yaml.safe_load(fh)
    except (OSError, yaml.YAMLError) as exc:
        logger.error(
            "WHAT: YAML ilegible (%s). WHY: %s. WHERE: load_from_yaml.",
            yaml_path,
            exc,
        )
        return _YAML_UNREADABLE

class OllamaTierRouter:
    """Enrutador de delegación por capacidad a modelos Ollama locales.

    Sin red en __init__ (los tests lo instancian con mock): la red solo se
    toca en métodos explícitos (ensure_models/warm_all/unload_all/
    loaded_tiers). Si Ollama no está disponible, esos métodos devuelven
    dicts con todo False para degradar a cloud sin excepción.

    Uso:
        router = OllamaTierRouter(client=OllamaClient())
        tier = router.tier_for_task("redactar resumen de calidad")  # QUALITY
        model = router.model_for(tier)  # "qwen2.5:14b"
    """

    def __init__(
        self,
        client: OllamaClient,
        specs: dict[CapabilityTier, OllamaTierSpec] | None = None,
    ) -> None:
        """Inicializa el router sin tocar la red.

        Args:
            client: Instancia de OllamaClient (o mock) para operar Ollama.
            specs: Mapeo tier -> spec. None usa los defaults del usuario.

        Raises:
            TypeError: si client no expone la API mínima (is_available).
        """
        if not hasattr(client, "is_available"):
            raise TypeError(
                "WHAT: client sin API mínima. "
                "WHY: se requiere is_available() para degradar a cloud. "
                "WHERE: __init__ de OllamaTierRouter."
            )
        self._client = client
        self._specs = specs if specs is not None else _default_specs()

    @staticmethod
    def load_from_yaml(path: Path | str) -> OllamaTierRouter:
        """Carga tiers y cliente desde un YAML (ver .opencode/config/ollama_models.yaml).

        Args:
            path: Ruta al YAML con formato 'ollama: {base_url, timeout, tiers}'.

        Returns:
            OllamaTierRouter con cliente (base_url/timeout) y specs del YAML;
            defaults si el YAML no existe, falta el bloque o falta un tier.

        Raises:
            TypeError: si la raíz del YAML no es dict o 'ollama' no es dict.
        """
        yaml_path = Path(path)
        if not yaml_path.is_file():
            logger.info("YAML no encontrado (%s); usando defaults.", yaml_path)
            return OllamaTierRouter(client=OllamaClient())
        raw = _load_yaml_file(yaml_path)
        if raw is _YAML_UNREADABLE:
            return OllamaTierRouter(client=OllamaClient())
        ollama_cfg = _ollama_config(raw)
        client = _client_from_yaml(ollama_cfg)
        specs = _specs_from_yaml(ollama_cfg)
        return OllamaTierRouter(client=client, specs=specs)

    def model_for(self, tier: CapabilityTier) -> str:
        """Devuelve el nombre del modelo Ollama para un tier.

        Args:
            tier: Tier de capacidad.

        Returns:
            Nombre del modelo (ej. "llama3.2:3b").

        Raises:
            KeyError: si el tier no está configurado en este router.
        """
        spec = self._specs.get(tier)
        if spec is None:
            raise KeyError(
                f"WHAT: tier '{tier.value}' no configurado. "
                f"WHY: specs solo incluyen {sorted(t.value for t in self._specs)}. "
                f"WHERE: model_for() en ollama_tiers.py."
            )
        return spec.model

    def keep_alive_for(self, tier: CapabilityTier) -> str:
        """Devuelve el keep_alive del tier (del YAML; default "5m").

        Args:
            tier: Tier de capacidad.

        Returns:
            keep_alive ("5m", "0", ...) o "5m" si el tier no existe.
        """
        spec = self._specs.get(tier)
        return spec.keep_alive if spec is not None else "5m"

    def tier_for_task(self, task: str) -> CapabilityTier | None:
        """Clasifica una tarea por capacidad usando keywords (sin LLM).

        Evalúa en orden EMBEDDING -> VISION -> CODING -> QUALITY -> FAST;
        el default es FAST (borradores, extracción, clasificación, formateo).

        Args:
            task: Descripción de la tarea (case-insensitive).

        Returns:
            CapabilityTier del tier local delegado, o None si la tarea es
            FRONTIER_ONLY (diseño/arquitectura/planning/síntesis/razonamiento/
            security audit/code review) y debe ir a cloud.
        """
        if is_frontier_only(task):
            return None
        lowered = task.lower()
        for tier, keywords in _TIER_KEYWORDS.items():
            if any(keyword in lowered for keyword in keywords):
                return tier
        return CapabilityTier.FAST

    def task_uses_local(self, task: str) -> bool:
        """Indica si la tarea se puede delegar a un modelo local.

        False si la tarea matchea FRONTIER_ONLY (diseño/arquitectura/planning/
        síntesis/razonamiento/security audit/code review); True en cualquier
        otro caso (incluido debugging: ADR-0069 manda debug -> CODING local).

        Args:
            task: Descripción de la tarea.

        Returns:
            True si el tier local es suficiente; False si requiere frontier.
        """
        return not is_frontier_only(task)

    def ensure_models(self) -> dict[CapabilityTier, bool]:
        """Garantiza que los modelos de cada tier estén disponibles en Ollama.

        Si Ollama no está disponible devuelve todo False (degradación a cloud,
        sin excepción). Para cada tier: si el modelo falta y auto_pull=True,
        intenta client.pull(); falla -> False con error logueado WHAT+WHY+WHERE.

        Returns:
            Dict tier -> True si el modelo está (o quedó) disponible.
        """
        if not self._client.is_available():
            logger.warning("Ollama no disponible; tiers degradados a cloud.")
            return {tier: False for tier in self._specs}
        known = set(self._client.list_models() or [])
        result: dict[CapabilityTier, bool] = {}
        for tier, spec in self._specs.items():
            if spec.model in known:
                result[tier] = True
                continue
            result[tier] = self._pull_if_needed(spec)
        return result

    def warm_all(self) -> dict[CapabilityTier, bool]:
        """Precarga los modelos de todos los tiers en RAM (client.warm).

        Returns:
            Dict tier -> True si el warm terminó sin excepción (o todo False
            si Ollama no está disponible).
        """
        if not self._client.is_available():
            return {tier: False for tier in self._specs}
        result: dict[CapabilityTier, bool] = {}
        for tier, spec in self._specs.items():
            try:
                self._client.warm(spec.model, spec.keep_alive)
                result[tier] = True
            except Exception as exc:  # noqa: BLE001
                logger.error(
                    "WHAT: warm falló para %s. WHY: %s. WHERE: warm_all.",
                    spec.model,
                    exc,
                )
                result[tier] = False
        return result

    def unload_all(self) -> dict[CapabilityTier, bool]:
        """Descarga los modelos de todos los tiers de la RAM (client.unload).

        Returns:
            Dict tier -> True si el unload terminó sin excepción (o todo False
            si Ollama no está disponible).
        """
        if not self._client.is_available():
            return {tier: False for tier in self._specs}
        result: dict[CapabilityTier, bool] = {}
        for tier, spec in self._specs.items():
            try:
                self._client.unload(spec.model)
                result[tier] = True
            except Exception as exc:  # noqa: BLE001
                logger.error(
                    "WHAT: unload falló para %s. WHY: %s. WHERE: unload_all.",
                    spec.model,
                    exc,
                )
                result[tier] = False
        return result

    def loaded_tiers(self) -> dict[CapabilityTier, bool]:
        """Indica qué tiers tienen su modelo cargado en RAM.

        Returns:
            Dict tier -> True si el modelo está en client.loaded_models()
            (o todo False si Ollama no está disponible).
        """
        if not self._client.is_available():
            return {tier: False for tier in self._specs}
        loaded = set(self._client.loaded_models() or [])
        return {tier: spec.model in loaded for tier, spec in self._specs.items()}

    # ------------------------------------------------------------------
    # Helpers internos
    # ------------------------------------------------------------------

    def _pull_if_needed(self, spec: OllamaTierSpec) -> bool:
        """Descarga el modelo si auto_pull está activo (True si quedó listo).

        Args:
            spec: Spec del tier cuyo modelo puede faltar.

        Returns:
            True si el modelo quedó disponible; False si no hay auto_pull o
            el pull falló (error logueado WHAT+WHY+WHERE, nunca silencioso).
        """
        if not spec.auto_pull:
            logger.info("Modelo %s no disponible y auto_pull=False.", spec.model)
            return False
        try:
            self._client.pull(spec.model)
            return True
        except Exception as exc:  # noqa: BLE001
            logger.error(
                "WHAT: fallo pull de %s. WHY: %s. WHERE: _pull_if_needed.",
                spec.model,
                exc,
            )
            return False
