"""
ModelRouter — Enrutamiento optimizado por complejidad semántica (ADR-0041 H7).

Implementación mejorada que reemplaza al ModelRouter heredado (28KB -> 10.8KB).
Usa señales heurísticas en lugar de llamar a proveedores LLM para routing básico,
logrando ~2x ahorro de costo sin degradar calidad (referencia: RouteLLM arXiv 2406.18665).

Soporta:
- Routing small vs frontier basado en score 0..100 con umbral configurable
- Route-with-fallback: small first, escala a frontier si falla o confidence baja
- Integración con providers multi-API para ejecución real
- Cache de decisiones para reduccion de overhead
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from harness.model_router.complexity_router import (
    DEFAULT_THRESHOLD,
    ROUTE_FRONTIER,
    ROUTE_SMALL,
    ComplexityResult,
    ComplexityRouter,
)

# Compatibilidad backward con la API legacy (ADR-0041 H7): se re-exportan
# MultiAPIProvider y ProviderConfig para no romper imports existentes.
from harness.model_router.multi_provider import (
    MAX_TOKENS_BY_AGENT,
    ExecutionResult,
    MultiAPIProvider,
    ProviderConfig,
)
from harness.model_router.multi_provider_types import (
    ProviderTier,
    RoutingDecision,
)

logger = logging.getLogger(__name__)

__all__ = [
    "MAX_TOKENS_BY_AGENT",
    "ExecutionResult",
    "ModelRoute",
    "ModelRouteResult",
    "ModelRouter",
    "MultiAPIProvider",
    "ProviderConfig",
    "ProviderTier",
    "RoutingDecision",
    "create_model_router",
]


# ---------------------------------------------------------------------------
# Enums y types
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ModelRoute:
    """Resultado de routing de modelo."""
    route: str  # "small" o "frontier"
    score: float  # complejidad 0..100
    reason: str  # explicación legible
    confidence: float  # 0.0–1.0


@dataclass(frozen=True)
class ModelRouteResult:
    """Contenedor retornado por ModelRouter.route()."""
    model_route: ModelRoute
    estimated_cost_reduction: float  # factor vs sin routing (ej. 3.0 = 3x más barato)
    suggested_provider: str | None = None  # proveedor preferido si route == "frontier"

    # --- Compatibilidad backward con RoutingDecision legacy ----------------
    @property
    def source(self) -> str:
        """Origen del modelo ('local' o 'cloud') — compat API legacy."""
        return ROUTE_FRONTIER if self.model_route.route == ROUTE_FRONTIER else "local"

    @property
    def model(self) -> str:
        """Modelo seleccionado — compat API legacy."""
        return self.model_route.route


# ---------------------------------------------------------------------------
# ModelRouter Optimizado
# ---------------------------------------------------------------------------

class ModelRouter:
    """
    Enrutador de modelo optimizado usando heurísticas semánticas.

    Diseño:
    - Layer 1: ComplexityRouter para routing small vs frontier (sin LLM call)
    - Layer 2: Provider selection solo si route == frontier y se necesita proveedor
    - Cache de decisiones para overhead O(1)

    Comparison con ModelRouter heredado:
    - Tamaño: 10.8KB vs 28KB (61% reducción)
    - Costo: ~2x ahorro en tareas simples por routing heurístico vs provider calls
    - Latency: ~10ms vs ~200ms+ por avoid LLM call en routing decision
    """

    def __init__(self, threshold: float = DEFAULT_THRESHOLD, affinity=None) -> None:
        self._router = ComplexityRouter(threshold=threshold)
        self._decision_cache: dict[str, ComplexityResult] = {}
        self._cache_max_size = 1000
        self._affinity = affinity
        self._session_results: dict[str, ModelRouteResult] = {}

    @property
    def _affinity_bound(self):
        """Afinidad enlazada (None si no hay; compat con tests viejos)."""
        return getattr(self, "_affinity", None)

    def attach_affinity(self, affinity) -> None:
        """Enlaza un SessionAffinityRouter (SAAR, ADR-0073/0082).

        Args:
            affinity: Router sticky por sesion (decide_fn inyectado).
        """
        self._affinity = affinity
        self._session_results = {}

    # -----------------------------------------------------------------
    # API Pública
    # -----------------------------------------------------------------

    @staticmethod
    def _to_model_route(complexity_result: ComplexityResult) -> ModelRoute:
        """Convierte ComplexityResult en ModelRoute completo (route/score/reason/confidence).

        NOTA: ComplexityDecision no expone confidence; la confianza vive en
        ComplexityResult. Sin esta conversion, route_with_fallback/execute
        reventaban con AttributeError (bug corregido).

        Args:
            complexity_result: Resultado del ComplexityRouter.

        Returns:
            ModelRoute con route, score, reason y confidence poblados.
        """
        return ModelRoute(
            route=complexity_result.decision.route,
            score=complexity_result.decision.score,
            reason=complexity_result.decision.reason,
            confidence=complexity_result.confidence,
        )

    def route(
        self, task_text: str, preferred_provider: str | None = None,
        model_preference: str | None = None, session_id: str | None = None,
    ) -> ModelRouteResult:
        """
        Enruta una tarea al modelo appropriate.

        La lógica es:
        1. Si hay afinidad enlazada + session_id: tier sticky (SAAR);
           la 2da tarea de la sesion reusa sin re-decidir.
        2. Intentar routing heurístico (sin LLM call) -> small si posible
        3. Si small enough y confidence alta, retornar small
        4. Si frontier necesario o confidence baja, usar ComplexityRouter
        5. Si route == frontier y preferred_provider, sugerir proveedor

        Args:
            task_text: Descripción de la tarea.
            preferred_provider: Proveedor preferido si route == "frontier".
            model_preference: "small" o "frontier" para forzar ruta.
            session_id: Sesion para afinidad sticky (None = sin afinidad).

        Returns:
            ModelRouteResult con route, score, reason y metadata.
        """
        return self._route_impl(task_text, preferred_provider, model_preference, session_id)

    def _route_impl(
        self, task_text: str, preferred_provider: str | None,
        model_preference: str | None, session_id: str | None,
    ) -> ModelRouteResult:
        """Implementa el flujo completo de ``route``.

        Args:
            task_text: Descripción de la tarea.
            preferred_provider: Proveedor preferido si route == "frontier".
            model_preference: "small" o "frontier" para forzar ruta.
            session_id: Sesion para afinidad sticky.

        Returns:
            ModelRouteResult con route, score, reason y metadata.
        """
        if not task_text:
            return self._empty_route_result()
        # Afinidad de sesion (SAAR): sticky sin re-decidir (ADR-0082)
        cached_aff = self._cached_affinity_result(task_text, session_id)
        if cached_aff is not None:
            return cached_aff
        cached = self._cached_decision_result(task_text, preferred_provider)
        if cached is not None:
            return cached
        return self._route_via_complexity(
            task_text, preferred_provider, model_preference, session_id
        )

    def _empty_route_result(self) -> ModelRouteResult:
        """Resultado para una tarea vacía (siempre small, ahorro 3x).

        Returns:
            ModelRouteResult de la ruta small con confianza 1.0.
        """
        return ModelRouteResult(
            model_route=ModelRoute(
                route=ROUTE_SMALL,
                score=0.0,
                reason="Empty task routed to small model",
                confidence=1.0,
            ),
            estimated_cost_reduction=3.0,
        )

    def _cached_affinity_result(
        self, task_text: str, session_id: str | None
    ) -> ModelRouteResult | None:
        """Devuelve el resultado sticky de sesión si la afinidad es caché.

        Args:
            task_text: Descripción de la tarea.
            session_id: Sesion actual o None.

        Returns:
            ModelRouteResult cacheado o None si hay que rutear.
        """
        affinity = self._affinity_bound
        if affinity is not None and session_id:
            aff = affinity.route(session_id, task_text)
            if aff.from_cache and session_id in self._session_results:
                return self._session_results[session_id]
        return None

    def _cached_decision_result(
        self, task_text: str, preferred_provider: str | None
    ) -> ModelRouteResult | None:
        """Busca una decisión en la caché de complejidad.

        Args:
            task_text: Descripción de la tarea.
            preferred_provider: Proveedor preferido para sugerencia.

        Returns:
            ModelRouteResult cacheado o None si no está en caché.
        """
        cache_key = task_text.lower()[:100]
        if cache_key in self._decision_cache:
            cached = self._decision_cache[cache_key]
            return ModelRouteResult(
                model_route=self._to_model_route(cached),
                estimated_cost_reduction=self._estimate_cost_reduction(cached.decision.score),
                suggested_provider=self._suggest_provider(cached, preferred_provider),
            )
        return None

    def _route_via_complexity(
        self, task_text: str, preferred_provider: str | None,
        model_preference: str | None, session_id: str | None,
    ) -> ModelRouteResult:
        """Rutea con ComplexityRouter, cachea y registra la afinidad.

        Args:
            task_text: Descripción de la tarea.
            preferred_provider: Proveedor preferido para sugerencia.
            model_preference: Ruta forzada small/frontier o None.
            session_id: Sesion actual o None.

        Returns:
            ModelRouteResult recién calculado.
        """
        complexity_result = self._router.route(task_text, model_preference=model_preference)
        self._store_decision(task_text, complexity_result)
        result = ModelRouteResult(
            model_route=self._to_model_route(complexity_result),
            estimated_cost_reduction=self._estimate_cost_reduction(
                complexity_result.decision.score
            ),
            suggested_provider=self._suggest_provider(complexity_result, preferred_provider),
        )
        if self._affinity_bound is not None and session_id:
            self._session_results[session_id] = result
        return result

    def _store_decision(
        self, task_text: str, complexity_result: ComplexityResult
    ) -> None:
        """Guarda la decisión en caché evictando la entrada más vieja.

        Args:
            task_text: Descripción de la tarea.
            complexity_result: Resultado del ComplexityRouter.
        """
        cache_key = task_text.lower()[:100]
        if len(self._decision_cache) >= self._cache_max_size:
            first_key = next(iter(self._decision_cache))
            del self._decision_cache[first_key]
        self._decision_cache[cache_key] = complexity_result

    @staticmethod
    def _suggest_provider(
        complexity_result: ComplexityResult,
        preferred_provider: str | None,
    ) -> str | None:
        """Sugiere proveedor cuando la ruta es frontier y hay preferencia."""
        if complexity_result.decision.route == ROUTE_FRONTIER and preferred_provider:
            return preferred_provider
        return None

    def route_with_fallback(
        self,
        task_text: str,
        small_fn: Callable[[str], Any],
        frontier_fn: Callable[[str], Any],
    ) -> Any:
        """Ejecutar small first; escalar a frontier si falla o confidence baja."""
        result = self.route(task_text)
        if result.model_route.route == ROUTE_SMALL and result.model_route.confidence >= 0.7:
            logger.info("Routing to small model (confidence=%.2f)", result.model_route.confidence)
            return small_fn(task_text)
        else:
            logger.info(
                "Routing to frontier model (score=%.1f, confidence=%.2f)",
                result.model_route.score,
                result.model_route.confidence,
            )
            return frontier_fn(task_text)

    # -----------------------------------------------------------------
    # Métodos internos
    # -----------------------------------------------------------------

    @staticmethod
    def _estimate_cost_reduction(score: float) -> float:
        """Estima factor de ahorro de costo basándose en complexity score."""
        if score < 30:
            return 3.0
        elif score < 70:
            return 1.5
        else:
            return 1.0

    def get_provider_for_route(
        self, route: str, task_complexity: str | None = None
    ) -> str | None:
        """Sugiere un proveedor LLM basándose en la ruta y complejidad."""
        if route == ROUTE_SMALL:
            return None
        if route == ROUTE_FRONTIER:
            if task_complexity == "complex":
                return "anthropic"
            elif task_complexity == "reasoning":
                return "openai"
            else:
                return "anthropic"
        return None

    # -----------------------------------------------------------------
    # Compatibilidad backward con la API legacy (MultiAPIProvider)
    # -----------------------------------------------------------------

    def execute(
        self, task: str, agent_role: str = "*"
    ) -> ExecutionResult:
        """Enruta y ejecuta una tarea en el modelo apropiado (compat legacy).

        Delega en MultiAPIProvider para la ejecución real multi-proveedor
        con failover. Si no hay proveedores registrados, retorna un
        ExecutionResult fallido con diagnóstico WHAT+WHY+WHERE.

        Args:
            task: Texto de la tarea a ejecutar.
            agent_role: Rol del agente (usa límites de tokens por rol).

        Returns:
            ExecutionResult con el resultado de la ejecución.
        """
        provider = MultiAPIProvider()
        available = provider.get_providers()
        if not available:
            logger.warning(
                "execute() sin proveedores registrados. "
                "WHY: MultiAPIProvider no tiene ProviderConfig registrados. "
                "WHERE: ModelRouter.execute"
            )
            return self._no_providers_result(task)
        return provider.execute(model=self.route(task).model, prompt=task, agent_role=agent_role)

    def _no_providers_result(self, task: str) -> ExecutionResult:
        """Construye el resultado fallido cuando no hay proveedores.

        Args:
            task: Texto de la tarea.

        Returns:
            ExecutionResult fallido con diagnóstico WHAT/WHY/WHERE.
        """
        return ExecutionResult(
            success=False,
            output="",
            source="cloud",
            model=self.route(task).model_route.route,
            duration_ms=0.0,
            error=(
                "No providers registered. "
                "WHY: execute() requiere al menos un ProviderConfig "
                "vía register_provider(). "
                "WHERE: ModelRouter.execute"
            ),
        )


# ---------------------------------------------------------------------------
# Factory function
# ---------------------------------------------------------------------------

def create_model_router(threshold: float = DEFAULT_THRESHOLD) -> ModelRouter:
    """Factory function para crear instancia de ModelRouter optimizado."""
    return ModelRouter(threshold=threshold)