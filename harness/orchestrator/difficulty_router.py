"""
Difficulty Router — clasifica la complejidad de una tarea y enruta
al pipeline adecuado (shallow vs deep).

Basado en research 2026:
  - Tareas simples (shallow): 1-2 subtasks, 1 agente, respuesta directa.
  - Tareas complejas (deep): 3+ subtasks, multi-agente, Plan-and-Execute completo.

Heurísticas de clasificación:
  1. Longitud del mensaje (chars)
  2. Cantidad de entidades/verbos técnicos
  3. Keywords de alta complejidad (arquitectura, diseño, investigación)
  4. Cantidad de dominios involucrados
  5. Presencia de ambigüedad o requisitos implícitos
"""


from __future__ import annotations

import logging
import os  # noqa: F401
import re
from dataclasses import dataclass, field
from enum import Enum  # noqa: F401
from typing import Any

from harness.orchestrator.difficulty_router_types import (  # noqa: F401
    _COMPLEXITY_TO_AGENTS,
    AMBIGUITY_PATTERNS,
    COMPLEX_SCORE_MAX,
    DOMAIN_KEYWORDS,
    ENV_MAX_FANOUT,
    HIGH_COMPLEXITY_KEYWORDS,
    LONG_TEXT_THRESHOLD_CHARS,
    LOW_COMPLEXITY_KEYWORDS,
    MAX_FANOUT_DEFAULT,
    MAX_FANOUT_XLARGE,
    MEDIUM_TEXT_THRESHOLD_CHARS,
    MODERATE_SCORE_MAX,
    SHORT_TEXT_THRESHOLD_CHARS,
    SIMPLE_SCORE_MAX,
    TECH_VERBS,
    TRIVIAL_SCORE_MAX,
    ComplexityLevel,
    PipelineType,
    ScaleDecider,
    resolve_max_fanout,
)

logger = logging.getLogger(__name__)


@dataclass
class ComplexityFeatures:
    """Features extraídas de una tarea para clasificación."""
    length_chars: int = 0
    word_count: int = 0
    high_complexity_matches: int = 0
    low_complexity_matches: int = 0
    tech_verb_count: int = 0
    ambiguity_count: int = 0
    domain_count: int = 0
    domains_found: list[str] = field(default_factory=list)
    has_bullet_points: bool = False
    has_code_blocks: bool = False
    estimated_subtasks: int = 1

    def score(self) -> float:
        """
        Puntaje de complejidad (0.0 = trivial, 1.0 = muy complejo).
        
        Contribuciones:
          - Longitud (>SHORT_TEXT_THRESHOLD_CHARS → +0.1;
            >MEDIUM_TEXT_THRESHOLD_CHARS → +0.2;
            >LONG_TEXT_THRESHOLD_CHARS → +0.3)
          - High complexity keywords: +0.15 c/u (max 0.4)
          - Tech verbs: +0.1 c/u (max 0.3)
          - Ambiguity: +0.1 c/u
          - Multi-domain: +0.15 c/u extra (max 0.3)
          - Bullet points: +0.1
          - Code blocks: +0.15
          - Low complexity keywords: -0.1 c/u
        """
        s = self._length_score()
        s += min(self.high_complexity_matches * 0.15, 0.4)
        s += min(self.tech_verb_count * 0.1, 0.3)
        s += self.ambiguity_count * 0.1
        s += self._domain_score()
        if self.has_bullet_points:
            s += 0.1
        if self.has_code_blocks:
            s += 0.15
        s -= min(self.low_complexity_matches * 0.1, 0.3)
        return max(0.0, min(1.0, s))

    def _length_score(self) -> float:
        """Contribucion al score por longitud del mensaje."""
        if self.length_chars > LONG_TEXT_THRESHOLD_CHARS:
            return 0.3
        if self.length_chars > MEDIUM_TEXT_THRESHOLD_CHARS:
            return 0.2
        if self.length_chars > SHORT_TEXT_THRESHOLD_CHARS:
            return 0.1
        return 0.0

    def _domain_score(self) -> float:
        """Contribucion al score por cantidad de dominios detectados."""
        if self.domain_count >= 3:
            return 0.3
        if self.domain_count >= 2:
            return 0.15
        return 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "length_chars": self.length_chars,
            "word_count": self.word_count,
            "high_complexity_matches": self.high_complexity_matches,
            "low_complexity_matches": self.low_complexity_matches,
            "tech_verb_count": self.tech_verb_count,
            "ambiguity_count": self.ambiguity_count,
            "domain_count": self.domain_count,
            "domains_found": self.domains_found,
            "has_bullet_points": self.has_bullet_points,
            "has_code_blocks": self.has_code_blocks,
            "score": round(self.score(), 3),
        }


class DifficultyRouter:
    """
    Router de dificultad que clasifica una tarea y determina el pipeline.

    OPTIMIZACION SWISS WATCH: Thresholds reducidos para maximizar paralelismo.
    Por defecto, toda tarea no trivial se enruta a DEEP (multi-agente, fan-out).

    Uso:
        router = DifficultyRouter()
        result = router.route("Implementar API REST con Docker y CI/CD")
        # result.complexity = ComplexityLevel.VERY_COMPLEX (por defecto)
        # result.pipeline = PipelineType.DEEP
    """

    def __init__(
        self,
        shallow_threshold: float = 0.10,
        deep_threshold: float = 0.20,
    ) -> None:
        """
        Args:
            shallow_threshold: Score ≤ este valor → SHALLOW pipeline.
            deep_threshold: Score ≥ este valor → DEEP pipeline.
        """
        self._shallow_threshold = shallow_threshold
        self._deep_threshold = deep_threshold

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def route(self, message: str) -> RoutingDecision:
        """
        Clasifica una tarea y devuelve la decisión de ruteo.

        Args:
            message: La tarea del usuario.

        Returns:
            RoutingDecision con nivel de complejidad, pipeline, y features.
        """
        features = self._extract_features(message)
        score = features.score()
        complexity = self._classify_complexity(score, features)
        pipeline = self._select_pipeline(complexity, features)

        return RoutingDecision(
            message=message,
            complexity=complexity,
            pipeline=pipeline,
            score=score,
            features=features,
        )

    def estimate_subtasks(self, message: str) -> int:
        """Estima cuántas subtasks generará esta tarea."""
        features = self._extract_features(message)
        return self._estimate_subtasks(features)

    def decide_scale(
        self, message: str, decider: ScaleDecider | None = None
    ) -> int:
        """Numero de agentes (fan-out) para ``message``, respetando el cap.

        WHAT: clasifica el mensaje y delega en ``ScaleDecider``. WHY: unifica
        clasificacion + cap de escalado (FR-C3). WHERE: coordinator (escalado).

        Args:
            message: Tarea del usuario.
            decider: Decisor inyectable; si es ``None`` usa ``ScaleDecider()``
                (lee el cap del env o ``MAX_FANOUT_DEFAULT``).

        Returns:
            Entero ``>= 1`` y ``<= max_fanout`` (nunca mayor que el cap).
        """
        decision = self.route(message)
        return (decider or ScaleDecider()).decide(decision.complexity)

    def route_slm(self, message: str, task_type: str = "classification") -> dict[str, Any]:
        """Recomienda la ruta de ejecución SLM-first (ADR-0034).

        Punto de integración con SlmRouter: para tareas de baja complejidad
        (TRIVIAL/SIMPLE -> SHALLOW pipeline) sugiere ejecución con modelo
        pequeño, reservando frontier para planning y razonamiento.

        Args:
            message: La tarea del usuario.
            task_type: tipo de tarea para SlmRouter (ver SLM_FRIENDLY_TASKS).

        Returns:
            Dict con decision (slm/frontier), pipeline, y score.
        """
        decision = self.route(message)
        difficulty = self._complexity_to_difficulty(decision.complexity)
        route = "frontier"
        # SHALLOW + tarea mecánica verificable -> SLM-first.
        if decision.pipeline == PipelineType.SHALLOW:
            try:
                from harness.orchestrator.slm_router import SlmRouter
                route = SlmRouter().decide(task_type, difficulty)
            except ImportError:
                route = "frontier"  # Fallback seguro
        return {
            "route": route,
            "pipeline": decision.pipeline.value,
            "score": round(decision.score, 3),
            "difficulty": difficulty,
        }

    def _complexity_to_difficulty(self, complexity: ComplexityLevel) -> int:
        """Mapea ComplexityLevel (0..4) a la escala 0..4 de SlmRouter."""
        mapping = {
            ComplexityLevel.TRIVIAL: 0,
            ComplexityLevel.SIMPLE: 1,
            ComplexityLevel.MODERATE: 2,
            ComplexityLevel.COMPLEX: 3,
            ComplexityLevel.VERY_COMPLEX: 4,
        }
        return mapping[complexity]

    # ------------------------------------------------------------------
    # Feature Extraction
    # ------------------------------------------------------------------

    def _extract_features(self, message: str) -> ComplexityFeatures:
        """Extrae features de complejidad de un mensaje."""
        if not message:
            return ComplexityFeatures()

        msg_lower = message.lower()
        words = msg_lower.split()
        features = ComplexityFeatures(
            length_chars=len(message),
            word_count=len(words),
        )
        features.high_complexity_matches = _count_matches(
            HIGH_COMPLEXITY_KEYWORDS, msg_lower
        )
        features.low_complexity_matches = _count_matches(
            LOW_COMPLEXITY_KEYWORDS, msg_lower
        )
        features.tech_verb_count = _count_matches(TECH_VERBS, msg_lower)
        features.ambiguity_count = sum(
            1 for p in AMBIGUITY_PATTERNS if re.search(p, msg_lower)
        )
        features.domains_found = _matched_domains(msg_lower)
        features.domain_count = len(features.domains_found)
        features.has_bullet_points = bool(re.search(r'(^|\n)\s*[*-]\s', message))
        features.has_code_blocks = bool(re.search(r'```|`[^`]+`', message))
        features.estimated_subtasks = self._estimate_subtasks(features)
        return features

    def _estimate_subtasks(self, features: ComplexityFeatures) -> int:
        """Estima subtasks basado en features."""
        base = 1
        base += features.tech_verb_count
        base += features.high_complexity_matches // 2
        base += max(0, features.domain_count - 1)
        if features.has_code_blocks:
            base += 1
        if features.length_chars > MEDIUM_TEXT_THRESHOLD_CHARS:
            base += 1
        # Cap at 16 subtasks (Swiss Watch: maximo paralelismo)
        return min(base, 16)

    # ------------------------------------------------------------------
    # Classification
    # ------------------------------------------------------------------

    def _classify_complexity(
        self, score: float, features: ComplexityFeatures,
    ) -> ComplexityLevel:
        """Clasifica el nivel de complejidad desde el score."""
        if score < TRIVIAL_SCORE_MAX:
            return ComplexityLevel.TRIVIAL
        elif score < SIMPLE_SCORE_MAX:
            return ComplexityLevel.SIMPLE
        elif score < MODERATE_SCORE_MAX:
            return ComplexityLevel.MODERATE
        elif score < COMPLEX_SCORE_MAX:
            return ComplexityLevel.COMPLEX
        else:
            return ComplexityLevel.VERY_COMPLEX

    def _select_pipeline(
        self, complexity: ComplexityLevel, features: ComplexityFeatures,
    ) -> PipelineType:
        """Selecciona el pipeline combinando score y complejidad.

        Los umbrales del constructor tienen prioridad cuando el score es > 0
        (``deep_threshold`` fuerza DEEP; ``shallow_threshold`` fuerza SHALLOW).
        En la zona intermedia se conserva el mapeo historico por complejidad.
        """
        score = features.score()
        if score > 0 and score >= self._deep_threshold:
            return PipelineType.DEEP
        if score > 0 and score <= self._shallow_threshold:
            return PipelineType.SHALLOW
        if complexity in (ComplexityLevel.TRIVIAL, ComplexityLevel.SIMPLE):
            return PipelineType.SHALLOW
        if complexity is ComplexityLevel.MODERATE:
            return PipelineType.STANDARD
        return PipelineType.DEEP

    # ------------------------------------------------------------------
    # Batch classification
    # ------------------------------------------------------------------

    def classify_batch(self, messages: list[str]) -> dict[str, RoutingDecision]:
        """Clasifica un batch de mensajes."""
        return {msg: self.route(msg) for msg in messages}


@dataclass
class RoutingDecision:
    """Decisión completa de ruteo para una tarea."""
    message: str
    complexity: ComplexityLevel
    pipeline: PipelineType
    score: float
    features: ComplexityFeatures

    @property
    def is_deep(self) -> bool:
        return self.pipeline == PipelineType.DEEP

    @property
    def is_shallow(self) -> bool:
        return self.pipeline == PipelineType.SHALLOW

    def to_dict(self) -> dict[str, Any]:
        return {
            "message": self.message[:100],
            "complexity": self.complexity.value,
            "pipeline": self.pipeline.value,
            "score": round(self.score, 3),
            "features": self.features.to_dict(),
        }

    def __repr__(self) -> str:
        return (
            f"RoutingDecision("
            f"complexity={self.complexity.value}, "
            f"pipeline={self.pipeline.value}, "
            f"score={self.score:.2f}, "
            f"domains={self.features.domains_found})"
        )


def _count_matches(keywords: set[str], msg_lower: str) -> int:
    """Cuenta keywords presentes en el mensaje en minusculas.

    Args:
        keywords: Coleccion de keywords.
        msg_lower: Mensaje normalizado.

    Returns:
        Numero de keywords contenidas en el mensaje.
    """
    return sum(1 for kw in keywords if kw in msg_lower)


def _matched_domains(msg_lower: str) -> list[str]:
    """Lista dominios con alguna keyword presente en el mensaje.

    Args:
        msg_lower: Mensaje normalizado.

    Returns:
        Dominios detectados en orden de DOMAIN_KEYWORDS.
    """
    return [
        domain
        for domain, keywords in DOMAIN_KEYWORDS.items()
        if any(kw in msg_lower for kw in keywords)
    ]
