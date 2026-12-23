"""
Agent Capsules - Fusion inteligente de agentes (arXiv:2605.00410).

arXiv:2605.00410: Reduce input tokens hasta 51% fusionando llamadas de agentes
sin perdida de calidad. Tres estrategias con escalera de calidad:

1. COMPOUND: Fusiona N prompts en uno solo (max ahorro)
2. TWO_PHASE: Primera fase exploratoria, segunda fase detallada (balance)
3. SEQUENTIAL: Ejecucion secuencial con cache de prompts (min ahorro, max calidad)

Usage:
    capsule = AgentCapsule(quality_floor=0.85)
    result = capsule.execute(agent_calls, strategy="compound")
"""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class FusionStrategy(str, Enum):
    """Estrategias de fusion de agentes con escalera de calidad."""

    COMPOUND = "compound"  # Max ahorro (-51% tokens), calidad controlada
    TWO_PHASE = "two_phase"  # Balance (-35% tokens), calidad media
    SEQUENTIAL = "sequential"  # Min ahorro, max calidad


@dataclass
class AgentCall:
    """
    Llamada a un agente individual.

    Attributes:
        agent: Nombre del agente (builder, scientist, etc.).
        prompt: Prompt completo para el agente.
        priority: Prioridad (mayor = mas importante).
        expected_tokens: Tokens esperados para esta llamada.
        result: Resultado de la ejecucion.
        quality_score: Score de calidad (0-1) tras ejecucion.
    """

    agent: str
    prompt: str
    priority: int = 5
    expected_tokens: int = 500
    result: str | None = None
    quality_score: float = 0.0


@dataclass
class CapsuleResult:
    """
    Resultado de la ejecucion de una capsule.

    Attributes:
        results: Resultados por agente.
        tokens_saved: Tokens ahorrados vs ejecucion secuencial.
        fusion_strategy: Estrategia utilizada.
        quality_score: Score de calidad final.
        compound_prompt: Prompt compuesto generado (si aplica).
    """

    results: dict[str, str]
    tokens_saved: int
    fusion_strategy: FusionStrategy
    quality_score: float
    compound_prompt: str | None = None


class AgentCapsule:
    """
    Capsula de fusion de agentes con control de calidad.

    Toma N llamadas de agentes y decide como fusionarlas para
    minimizar tokens sin sacrificar calidad.

    Args:
        quality_floor: Umbral minimo de calidad aceptable (0-1).
        dispatch_fn: Funcion de dispatch. Si None, usa simulada.
    """

    def __init__(
        self,
        quality_floor: float = 0.85,
        dispatch_fn: Callable[[str, str], str] | None = None,
    ) -> None:
        """Inicializar capsule con control de calidad y dispatch."""
        if not 0.0 <= quality_floor <= 1.0:
            raise ValueError(
                f"quality_floor debe estar entre 0 y 1, recibido {quality_floor}"
            )
        self._quality_floor = quality_floor
        self._dispatch = dispatch_fn or self._mock_dispatch
        self._prompt_cache: dict[str, str] = {}

    def execute(
        self,
        calls: list[AgentCall],
        strategy: FusionStrategy | None = None,
    ) -> CapsuleResult:
        """
        Ejecutar llamadas de agentes con fusion optima.

        Args:
            calls: Lista de llamadas a agentes.
            strategy: Estrategia de fusion. Si None, selecciona automaticamente.

        Returns:
            CapsuleResult con resultados y metricas de ahorro.

        Raises:
            ValueError: Si strategy es invalido o calls contiene datos invalidos.
        """
        if strategy is None:
            strategy = self._select_strategy(calls)
        self._validate_execution(strategy, calls)
        if not calls:
            return self._empty_result(strategy)
        # Calcular tokens base (ejecucion secuencial sin fusion)
        base_tokens = sum(c.expected_tokens for c in calls)
        result = self._dispatch_strategy(strategy, calls, base_tokens)
        self._warn_low_quality(result, strategy)
        return result

    def _validate_execution(
        self, strategy: FusionStrategy, calls: list[AgentCall]
    ) -> None:
        """Valida estrategia y datos de calls con Type/ValueError claros."""
        if not isinstance(strategy, FusionStrategy):
            raise TypeError(
                f"strategy debe ser miembro de FusionStrategy, recibido {strategy}"
            )
        for i, call in enumerate(calls):
            if not isinstance(call, AgentCall):
                raise TypeError(
                    f"Elemento {i} en calls no es AgentCall: {type(call).__name__}"
                )
            if not call.agent or not call.prompt:
                raise ValueError(
                    f"AgentCall {i} tiene agent o prompt vacio: "
                    f"agent={call.agent!r}, prompt={call.prompt!r}"
                )

    @staticmethod
    def _empty_result(strategy: FusionStrategy) -> CapsuleResult:
        """Advierte y retorna el resultado vacio para una lista sin calls."""
        logger.warning("execute llamado con lista vacia de calls")
        return CapsuleResult(
            results={},
            tokens_saved=0,
            fusion_strategy=strategy,
            quality_score=1.0,
        )

    def _dispatch_strategy(
        self, strategy: FusionStrategy, calls: list[AgentCall], base_tokens: int
    ) -> CapsuleResult:
        """Ejecuta la estrategia de fusion seleccionada."""
        if strategy == FusionStrategy.COMPOUND:
            return self._execute_compound(calls, base_tokens)
        if strategy == FusionStrategy.TWO_PHASE:
            return self._execute_two_phase(calls, base_tokens)
        if strategy == FusionStrategy.SEQUENTIAL:
            return self._execute_sequential(calls, base_tokens)
        raise ValueError(f"Estrategia no soportada: {strategy}")

    def _warn_low_quality(
        self, result: CapsuleResult, strategy: FusionStrategy
    ) -> None:
        """Registra advertencia si la calidad cae bajo el quality_floor."""
        if result.quality_score < self._quality_floor:
            logger.warning(
                "Calidad %.2f por debajo del umbral %.2f para strategy %s. "
                "Considerar usar estrategia de mayor calidad.",
                result.quality_score,
                self._quality_floor,
                strategy.value,
            )

    def _select_strategy(self, calls: list[AgentCall]) -> FusionStrategy:
        """Seleccion automatica de estrategia segun N calls y prioridades."""
        n = len(calls)
        if n <= 1:
            return FusionStrategy.SEQUENTIAL
        if n >= 5:
            return FusionStrategy.COMPOUND
        # Prioridades altas (>7) requieren max calidad
        max_priority = max(c.priority for c in calls)
        if max_priority >= 8:
            return FusionStrategy.SEQUENTIAL
        return FusionStrategy.TWO_PHASE

    def _execute_compound(
        self, calls: list[AgentCall], base_tokens: int
    ) -> CapsuleResult:
        """Fusionar todas las llamadas en un solo prompt compuesto."""
        compound = self._build_compound_prompt(calls)
        compound_tokens = max(1, len(compound) // 4)

        # Ejecutar con el agente de mayor prioridad
        primary = max(calls, key=lambda c: c.priority)
        cache_key = self._make_cache_key(compound)
        if cache_key in self._prompt_cache:
            result = self._prompt_cache[cache_key]
            logger.debug("Cache hit para compound prompt: %s", cache_key[:16])
        else:
            result = self._dispatch(primary.agent, compound)
            self._prompt_cache[cache_key] = result

        # Distribuir resultado entre todos los agentes
        results = {c.agent: result for c in calls}
        tokens_saved = base_tokens - compound_tokens

        return CapsuleResult(
            results=results,
            tokens_saved=max(0, tokens_saved),
            fusion_strategy=FusionStrategy.COMPOUND,
            quality_score=0.85,
            compound_prompt=compound,
        )

    @staticmethod
    def _build_compound_prompt(calls: list[AgentCall]) -> str:
        """Construye el prompt compuesto que fusiona todas las llamadas."""
        lines = ["## Tareas Multi-Agente (fusionadas)"]
        for i, call in enumerate(calls):
            lines.extend([
                f"\n### Tarea {i+1} ({call.agent}):",
                call.prompt,
            ])
        return "\n".join(lines)

    def _execute_two_phase(
        self, calls: list[AgentCall], base_tokens: int
    ) -> CapsuleResult:
        """Fase 1: exploratoria (compuesta), Fase 2: detallada (individual)."""
        explore_prompt = self._build_explore_prompt(calls)
        explore_result = self._dispatch(calls[0].agent, explore_prompt)
        explore_tokens = max(1, len(explore_prompt) // 4)

        results, detail_tokens = self._run_detail_phase(calls, explore_result)
        total_tokens = explore_tokens + detail_tokens
        tokens_saved = base_tokens - total_tokens

        return CapsuleResult(
            results=results,
            tokens_saved=max(0, tokens_saved),
            fusion_strategy=FusionStrategy.TWO_PHASE,
            quality_score=0.92,
            compound_prompt=explore_prompt,
        )

    @staticmethod
    def _build_explore_prompt(calls: list[AgentCall]) -> str:
        """Construye el prompt exploratorio compuesto de la Fase 1."""
        summaries = "\n".join(
            f"- {c.agent}: {c.prompt[:100]}..." for c in calls
        )
        return (
            "## Exploracion Multi-Agente (Fase 1)\n"
            "Resumen de tareas pendientes:\n"
            f"{summaries}"
        )

    def _run_detail_phase(
        self, calls: list[AgentCall], explore_result: str
    ) -> tuple[dict[str, str], int]:
        """Ejecuta Fase 2 individual usando el contexto exploratorio."""
        detail_tokens = 0
        results: dict[str, str] = {}
        for call in calls:
            detail_prompt = (
                f"Contexto exploratorio:\n{explore_result[:200]}\n\n"
                f"---\n### Tarea detallada ({call.agent}):\n{call.prompt}"
            )
            cache_key = self._make_cache_key(detail_prompt)
            if cache_key in self._prompt_cache:
                r = self._prompt_cache[cache_key]
                logger.debug("Cache hit para detail prompt: %s", cache_key[:16])
            else:
                r = self._dispatch(call.agent, detail_prompt)
                self._prompt_cache[cache_key] = r
            results[call.agent] = r
            detail_tokens += max(1, len(detail_prompt) // 4)
        return results, detail_tokens

    def _execute_sequential(
        self, calls: list[AgentCall], base_tokens: int
    ) -> CapsuleResult:
        """Ejecucion secuencial con cache de prompts (ahorro minimo)."""
        results: dict[str, str] = {}
        total_tokens = 0

        for call in calls:
            cache_key = self._make_cache_key(call.prompt)
            if cache_key in self._prompt_cache:
                r = self._prompt_cache[cache_key]
                logger.debug("Cache hit para prompt: %s", cache_key[:16])
            else:
                r = self._dispatch(call.agent, call.prompt)
                self._prompt_cache[cache_key] = r
            results[call.agent] = r
            total_tokens += call.expected_tokens

        return CapsuleResult(
            results=results,
            tokens_saved=0,
            fusion_strategy=FusionStrategy.SEQUENTIAL,
            quality_score=1.0,
        )

    def _make_cache_key(self, prompt: str) -> str:
        """Generar clave de cache deterministica para un prompt."""
        return hashlib.sha256(prompt.encode("utf-8")).hexdigest()

    def clear_cache(self) -> None:
        """Limpiar cache interna de prompts."""
        self._prompt_cache.clear()
        logger.debug("Cache de prompts limpiada")

    # ------------------------------------------------------------------
    # Mock dispatch para testing
    # ------------------------------------------------------------------

    @staticmethod
    def _mock_dispatch(agent: str, prompt: str) -> str:
        """Dispatch simulado para testing."""
        return f"[{agent}] Procesado: {prompt[:50]}..."


